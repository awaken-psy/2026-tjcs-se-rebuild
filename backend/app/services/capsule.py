"""Capsule business logic service."""
import json
from datetime import datetime, timezone

from geoalchemy2 import WKTElement
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.capsule import Capsule, CapsuleStatus, UnlockType, Visibility
from app.schemas.capsule import CapsuleCreate, CapsuleUpdate


async def create_capsule(
    db: AsyncSession, user_id: int, data: CapsuleCreate
) -> Capsule:
    """
    Create a new capsule at GPS location.

    Per D-01: Capsules are created as drafts by default.
    """
    # Convert tags list to JSON string for SQLite compatibility
    tags_json = json.dumps(data.tags) if data.tags else None

    capsule = Capsule(
        title=data.title,
        content=data.content,
        location=WKTElement(f"POINT({data.longitude} {data.latitude})", srid=4326),
        elevation=data.elevation,
        geofence_radius=data.geofence_radius,
        tags=tags_json,
        visibility=data.visibility,
        unlock_type=data.unlock_type,
        unlock_at=data.unlock_at,
        status=CapsuleStatus.draft,  # Per D-01: always created as draft
        creator_id=user_id,
    )
    db.add(capsule)
    await db.commit()
    await db.refresh(capsule)
    return capsule


async def get_capsule_by_id(
    db: AsyncSession, capsule_id: int, include_deleted: bool = False
) -> Capsule | None:
    """
    Get a capsule by ID.

    Per D-23: Soft deleted capsules are excluded by default.
    """
    query = select(Capsule).where(Capsule.id == capsule_id)

    if not include_deleted:
        query = query.where(Capsule.is_deleted == False)

    result = await db.execute(query)
    return result.scalar_one_or_none()


async def get_capsules_by_user(
    db: AsyncSession,
    user_id: int,
    status: CapsuleStatus | None = None,
    visibility: Visibility | None = None,
    unlock_type: UnlockType | None = None,
    search: str | None = None,
    include_deleted: bool = False,
    offset: int = 0,
    limit: int = 20,
    sort_by: str = "created_at",
) -> tuple[list[Capsule], int]:
    """
    List capsules for a specific user with filtering, search, and pagination.

    Filters:
    - status: Filter by capsule status
    - visibility: Filter by visibility level
    - unlock_type: Filter by unlock type
    - search: Search in title, content, and tags (case-insensitive)

    Sorting:
    - sort_by: Sort by created_at (default) or unlock_at

    Returns (capsules, total_count).
    """
    from sqlalchemy import or_

    query = select(Capsule).where(Capsule.creator_id == user_id)

    # Apply filters
    if status is not None:
        query = query.where(Capsule.status == status)

    if visibility is not None:
        query = query.where(Capsule.visibility == visibility)

    if unlock_type is not None:
        query = query.where(Capsule.unlock_type == unlock_type)

    if search:
        # Search in title, content, and tags fields (case-insensitive)
        search_pattern = f"%{search}%"
        query = query.where(
            or_(
                Capsule.title.ilike(search_pattern),
                Capsule.content.ilike(search_pattern),
                Capsule.tags.ilike(search_pattern),
            )
        )

    if not include_deleted:
        query = query.where(Capsule.is_deleted == False)

    # Count total matching records
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    # Dynamic sorting
    sort_column = (
        Capsule.unlock_at if sort_by == "unlock_at"
        else Capsule.created_at
    )
    # Apply pagination at database level
    query = query.order_by(sort_column.desc()).offset(offset).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all()), total


async def verify_ownership(capsule: Capsule, user_id: int) -> bool:
    """Verify that the user owns the capsule."""
    return capsule.creator_id == user_id


async def verify_editable(capsule: Capsule) -> bool:
    """
    Verify that the capsule can be edited.

    Per D-17, D-18, D-19: Only capsules with status != 'unlocked' can be edited.
    """
    return capsule.status != CapsuleStatus.unlocked


async def update_capsule(
    db: AsyncSession, capsule: Capsule, data: CapsuleUpdate
) -> Capsule:
    """
    Update capsule fields.

    Per D-17: All fields editable before unlock.
    Per D-19: 403 if status == unlocked.
    """
    update_data = data.model_dump(exclude_unset=True)

    # Handle location update if provided
    if "latitude" in update_data or "longitude" in update_data:
        # Extract current lat/lng from PostGIS Geometry using ST_Y/ST_X
        # PostGIS stores POINT(longitude latitude), ST_Y gives latitude, ST_X gives longitude
        result = await db.execute(
            select(
                func.ST_Y(Capsule.location),
                func.ST_X(Capsule.location),
            ).where(Capsule.id == capsule.id)
        )
        row = result.one()
        current_lat = row[0] or 0.0
        current_lng = row[1] or 0.0

        lat = update_data.pop("latitude", current_lat)
        lng = update_data.pop("longitude", current_lng)

        # Update geometry with new coordinates
        capsule.location = WKTElement(f"POINT({lng} {lat})", srid=4326)

    # Handle tags update (convert list to JSON string)
    if "tags" in update_data and update_data["tags"] is not None:
        update_data["tags"] = json.dumps(update_data["tags"])

    # Update all provided fields
    for field, value in update_data.items():
        if hasattr(capsule, field):
            setattr(capsule, field, value)

    capsule.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(capsule)
    return capsule


async def publish_capsule(db: AsyncSession, capsule: Capsule) -> Capsule:
    """
    Publish a draft capsule.

    Per D-03, D-06: Immediate draft -> published transition.
    """
    if capsule.status != CapsuleStatus.draft:
        raise ValueError(f"Cannot publish capsule with status '{capsule.status.value}'")

    capsule.status = CapsuleStatus.published
    capsule.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(capsule)
    return capsule


async def soft_delete_capsule(db: AsyncSession, capsule: Capsule) -> Capsule:
    """
    Soft delete a capsule.

    Per D-23, D-24: Sets is_deleted=True and deleted_at timestamp.
    Per D-06: Also deletes MinIO files (cascade).
    """
    # Delete MinIO files (per D-06: cascade delete)
    from app.services.cleanup import cleanup_capsule_media

    try:
        await cleanup_capsule_media(db, capsule.id)
    except Exception as e:
        # Log error but continue with soft delete
        print(f"MinIO cleanup failed for capsule {capsule.id}: {e}")

    capsule.is_deleted = True
    capsule.deleted_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(capsule)
    return capsule
