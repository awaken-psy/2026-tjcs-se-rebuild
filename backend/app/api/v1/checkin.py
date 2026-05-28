"""Location check-in and batch unlock API endpoints.

Per D-08 to D-13, D-21 to D-24: location-triggered capsule unlock.
- POST /checkin: User reports location, receives nearby unlockable capsules
- POST /unlock/batch: User unlocks capsules after verifying geofence
"""

import json
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from geoalchemy2 import Geography
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.auth import get_current_user
from app.database import get_db, AsyncSessionLocal
from app.models.bookmark import Bookmark
from app.models.capsule import Capsule, CapsuleStatus, UnlockType
from app.models.user import User
from app.schemas.unlock import (
    BatchUnlockRequest,
    BatchUnlockResponse,
    CheckinRequest,
    CheckinResponse,
    FailedUnlock,
    MediaRefResponse,
    UnlockableCapsulePreview,
    UnlockedCapsuleContent,
)
from app.services.push import get_push_service

logger = logging.getLogger(__name__)

router = APIRouter()

# In-memory checkin timestamps for 30-second rate limit (D-10)
# user_id -> last checkin timestamp (UTC)
_checkin_last_time: dict[int, datetime] = {}


def _enforce_checkin_rate_limit(user_id: int) -> None:
    """Per D-10: 30-second rate limit on checkin.

    Uses a separate in-memory dict (not the existing RateLimiter which
    uses a sliding window). Here we only need to enforce 1 request per
    30 seconds per user.
    """
    now = datetime.now(timezone.utc)
    last = _checkin_last_time.get(user_id)

    if last is not None:
        elapsed = (now - last).total_seconds()
        if elapsed < 30:
            retry_after = int(30 - elapsed) + 1
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "detail": "Too many requests",
                    "retry_after": retry_after,
                },
            )

    _checkin_last_time[user_id] = now


def _build_user_point(longitude: float, latitude: float):
    """Build a PostGIS geography point from lon/lat."""
    return func.ST_SetSRID(func.ST_MakePoint(longitude, latitude), 4326).cast(
        Geography
    )


@router.post("/checkin", response_model=CheckinResponse)
async def checkin(
    request: CheckinRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """User location check-in. Returns nearby unlockable capsules (D-08, D-22, D-23, D-24).

    Per D-10: Rate limited to 1 request per 30 seconds per user.
    Per D-22: Queries capsules within 1km radius.
    Per D-24: Returns preview (title + tags + distance), not full content.
    """
    # D-10: Rate limit check
    _enforce_checkin_rate_limit(current_user.id)

    user_point = _build_user_point(request.longitude, request.latitude)
    now = datetime.now(timezone.utc)

    # D-22: Query published capsules within 1km using ST_DWithin
    stmt = (
        select(
            Capsule,
            func.ST_Distance(
                Capsule.location.cast(Geography),
                user_point,
            ).label("distance_meters"),
        )
        .where(Capsule.status == CapsuleStatus.published)
        .where(Capsule.is_deleted == False)  # noqa: E712
        .where(
            func.ST_DWithin(
                Capsule.location.cast(Geography),
                user_point,
                1000,  # D-22: 1km radius
            )
        )
    )

    result = await db.execute(stmt)
    rows = result.all()

    nearby: list[UnlockableCapsulePreview] = []

    for capsule, distance_meters in rows:
        # D-23: Filter by unlock conditions
        if capsule.unlock_type == UnlockType.time:
            # Time trigger: unlock_at must have passed
            # Handle both naive and aware datetimes for comparison
            capsule_unlock_at = capsule.unlock_at
            if capsule_unlock_at is not None:
                # If naive, assume UTC
                if capsule_unlock_at.tzinfo is None:
                    capsule_unlock_at = capsule_unlock_at.replace(tzinfo=timezone.utc)
            if capsule_unlock_at is None or capsule_unlock_at > now:
                continue
        elif capsule.unlock_type == UnlockType.location:
            # Location trigger: must be within geofence_radius
            if distance_meters > capsule.geofence_radius:
                continue
        # UnlockType.none: always unlockable (no additional check needed)

        # D-24: Return preview with title + tags + distance
        nearby.append(
            UnlockableCapsulePreview(
                id=capsule.id,
                title=capsule.title,
                tags=capsule.tags,
                unlock_type=capsule.unlock_type,
                distance_meters=round(distance_meters, 1),
                geofence_radius=capsule.geofence_radius,
            )
        )

    # Sort by distance (nearest first)
    nearby.sort(key=lambda x: x.distance_meters)

    return CheckinResponse(nearby_unlockable=nearby)


@router.post("/unlock/batch", response_model=BatchUnlockResponse)
async def batch_unlock(
    request: BatchUnlockRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Batch unlock capsules after verifying geofence (D-11, D-12, D-13).

    Per D-11: Validates geofence before unlock.
    Per D-12: Updates status to unlocked and increments unlocks_count.
    Per D-13: Sends push notifications to creator and bookmarkers.
    """
    user_point = _build_user_point(request.longitude, request.latitude)
    now = datetime.now(timezone.utc)

    unlocked_list: list[UnlockedCapsuleContent] = []
    failed_list: list[FailedUnlock] = []

    for capsule_id in request.capsule_ids:
        # Fetch capsule
        capsule = await db.get(Capsule, capsule_id)

        if capsule is None:
            failed_list.append(
                FailedUnlock(capsule_id=capsule_id, reason="Capsule not found")
            )
            continue

        # Must be published and not deleted
        if capsule.status != CapsuleStatus.published or capsule.is_deleted:
            failed_list.append(
                FailedUnlock(
                    capsule_id=capsule_id,
                    reason=f"Invalid status: {capsule.status.value}",
                )
            )
            continue

        # D-11, D-12: Verify unlock conditions
        if capsule.unlock_type == UnlockType.time:
            # Handle both naive and aware datetimes for comparison
            capsule_unlock_at = capsule.unlock_at
            if capsule_unlock_at is not None:
                # If naive, assume UTC
                if capsule_unlock_at.tzinfo is None:
                    capsule_unlock_at = capsule_unlock_at.replace(tzinfo=timezone.utc)
            if capsule_unlock_at is None or capsule_unlock_at > now:
                failed_list.append(
                    FailedUnlock(
                        capsule_id=capsule_id,
                        reason="Time unlock condition not met",
                    )
                )
                continue

        elif capsule.unlock_type == UnlockType.location:
            # Verify user is within geofence_radius using ST_Distance
            # Use a separate session to avoid greenlet issues with loaded objects
            async with AsyncSessionLocal() as extract_db:
                dist_stmt = text("""
                    SELECT ST_Distance(
                        (SELECT location FROM capsules WHERE id = :capsule_id)::geography,
                        ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography
                    )
                """)
                dist_result = await extract_db.execute(
                    dist_stmt,
                    {"capsule_id": capsule_id, "lat": request.latitude, "lng": request.longitude}
                )
                distance = dist_result.scalar()

            if distance is None or distance > capsule.geofence_radius:
                failed_list.append(
                    FailedUnlock(
                        capsule_id=capsule_id,
                        reason="User not within geofence radius",
                    )
                )
                continue

        # UnlockType.none: no verification needed (D-12)

        # Capture capsule data before flush to avoid expired object issues
        capsule_data = {
            "id": capsule.id,
            "title": capsule.title,
            "content": capsule.content,
            "tags": capsule.tags,
            "visibility": capsule.visibility,
            "unlock_type": capsule.unlock_type,
            "creator_id": capsule.creator_id,
            "views_count": capsule.views_count,
            "likes_count": capsule.likes_count,
            "unlocks_count": capsule.unlocks_count,
            "created_at": capsule.created_at,
            "updated_at": capsule.updated_at,
            "media_refs": list(capsule.media_refs),
        }

        # Perform unlock
        capsule.status = CapsuleStatus.unlocked
        capsule.unlocks_count += 1
        await db.flush()

        # Extract lat/lng from POINT geometry using ST_X and ST_Y
        # Use a separate session to avoid greenlet issues
        async with AsyncSessionLocal() as extract_db:
            lat_stmt = text("SELECT ST_Y(location) FROM capsules WHERE id = :capsule_id")
            lng_stmt = text("SELECT ST_X(location) FROM capsules WHERE id = :capsule_id")
            lat_result = await extract_db.execute(lat_stmt, {"capsule_id": capsule_id})
            lng_result = await extract_db.execute(lng_stmt, {"capsule_id": capsule_id})
            latitude = lat_result.scalar() or 0.0
            longitude = lng_result.scalar() or 0.0

        # Load media refs for response
        media_refs = [
            MediaRefResponse(
                id=mr.id,
                object_key=mr.object_key,
                content_type=mr.content_type,
                order=mr.order,
            )
            for mr in capsule_data["media_refs"]
        ]

        # Parse tags from JSON string if needed
        raw_tags = capsule_data["tags"]
        parsed_tags = None
        if raw_tags:
            try:
                parsed_tags = json.loads(raw_tags) if isinstance(raw_tags, str) else raw_tags
            except (json.JSONDecodeError, TypeError):
                parsed_tags = None

        unlocked_list.append(
            UnlockedCapsuleContent(
                id=capsule_data["id"],
                title=capsule_data["title"],
                content=capsule_data["content"],
                latitude=latitude,
                longitude=longitude,
                tags=parsed_tags,
                visibility=capsule_data["visibility"],
                unlock_type=capsule_data["unlock_type"],
                creator_id=capsule_data["creator_id"],
                views_count=capsule_data["views_count"],
                likes_count=capsule_data["likes_count"],
                unlocks_count=capsule_data["unlocks_count"],
                created_at=capsule_data["created_at"],
                updated_at=capsule_data["updated_at"],
                media_refs=media_refs if media_refs else None,
            )
        )

    await db.commit()

    # D-13: Push notifications for all successfully unlocked capsules
    if unlocked_list:
        await _send_unlock_notifications(db, unlocked_list, current_user.id)

    return BatchUnlockResponse(unlocked=unlocked_list, failed=failed_list)


async def _send_unlock_notifications(
    db: AsyncSession,
    unlocked: list[UnlockedCapsuleContent],
    current_user_id: int,
) -> None:
    """Send push notifications to capsule creator and bookmarkers (D-13, D-17).

    Per D-18: Notifications sent immediately on unlock.
    Per D-19: Content is title + hint text, not full capsule content.
    Per D-20: Push failures are logged only.
    """
    push_service = get_push_service()

    # Send notification per capsule to its specific audience
    for capsule_content in unlocked:
        # Collect users to notify for this specific capsule
        user_ids_to_notify: set[int] = set()

        # Notify creator (if not the user who unlocked)
        if (
            capsule_content.creator_id is not None
            and capsule_content.creator_id != current_user_id
        ):
            user_ids_to_notify.add(capsule_content.creator_id)

        # Notify all bookmarkers of this capsule
        bookmark_stmt = select(Bookmark.user_id).where(
            Bookmark.capsule_id == capsule_content.id,
            Bookmark.user_id != current_user_id,
        )
        bookmark_result = await db.execute(bookmark_stmt)
        bookmark_user_ids = list(bookmark_result.scalars().all())
        user_ids_to_notify.update(bookmark_user_ids)

        if not user_ids_to_notify:
            continue

        title = f"胶囊解锁: {capsule_content.title}"
        content = "你埋下的时光胶囊解锁了"

        try:
            await push_service.send_notification(
                db=db,
                user_ids=list(user_ids_to_notify),
                title=title,
                content=content,
                extra={"capsule_id": capsule_content.id, "type": "unlock"},
            )
        except Exception:
            # Per D-20: Push failures logged only
            logger.exception(
                "Failed to send unlock notification for capsule %d",
                capsule_content.id,
            )
