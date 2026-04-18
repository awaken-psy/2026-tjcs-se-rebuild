"""Capsule CRUD API endpoints for capsule management."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.auth import get_current_user
from app.database import get_db
from app.models.bookmark import Bookmark
from app.models.capsule import Capsule, CapsuleStatus, UnlockType, Visibility
from app.models.capsule_view import CapsuleView
from app.models.friendship import Friendship, FriendshipStatus
from app.models.user import User
from app.schemas.capsule import (
    CapsuleCreate,
    CapsuleListResponse,
    CapsuleResponse,
    CapsuleUpdate,
)
from app.schemas.stats import CapsuleStats, CapsuleStatsResponse
from app.schemas.user import ErrorResponse
from app.services.capsule import (
    create_capsule,
    get_capsule_by_id,
    get_capsules_by_user,
    publish_capsule,
    soft_delete_capsule,
    update_capsule,
    verify_editable,
    verify_ownership,
)
from app.services.stats import (
    get_capsule_stats,
    get_user_capsules_stats,
    increment_likes,
    record_view,
)

router = APIRouter(prefix="/capsules", tags=["capsules"])


@router.post(
    "",
    response_model=CapsuleResponse,
    status_code=201,
    responses={
        401: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
async def create_capsule_endpoint(
    body: CapsuleCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CapsuleResponse:
    """Create a new capsule at GPS location. Per D-01: created as draft."""
    capsule = await create_capsule(db, current_user.id, body)
    return await _build_response(capsule, db)


@router.get(
    "",
    response_model=CapsuleListResponse,
    responses={401: {"model": ErrorResponse}},
)
async def list_capsules_endpoint(
    status: CapsuleStatus | None = Query(None, description="Filter by capsule status"),
    visibility: Visibility | None = Query(None, description="Filter by capsule visibility"),
    unlock_type: UnlockType | None = Query(None, description="Filter by unlock type"),
    search: str | None = Query(None, description="Search in title, content, and tags"),
    sort_by: str = Query("created_at", description="Sort field: created_at or unlock_at"),
    page: int = Query(1, ge=1, le=100, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CapsuleListResponse:
    """List user's capsules with filtering and search support.

    Filters:
    - status: Filter by capsule status (draft, pending, published, unlocked)
    - visibility: Filter by visibility (private, friends, public)
    - unlock_type: Filter by unlock type (time, location, none)
    - search: Search in title, content, and tags fields

    Sorting:
    - sort_by: Sort by created_at or unlock_at (descending)
    """
    offset = (page - 1) * page_size

    # Validate sort_by
    if sort_by not in ("created_at", "unlock_at"):
        sort_by = "created_at"

    capsules, total = await get_capsules_by_user(
        db,
        current_user.id,
        status=status,
        visibility=visibility,
        unlock_type=unlock_type,
        search=search,
        offset=offset,
        limit=page_size,
        sort_by=sort_by,
    )
    items = [await _build_response(c, db) for c in capsules]
    return CapsuleListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get(
    "/stats",
    response_model=CapsuleStatsResponse,
    responses={
        401: {"model": ErrorResponse},
    },
)
async def get_capsules_stats_endpoint(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CapsuleStatsResponse:
    """Get statistics for all capsules owned by current user."""
    stats_list, total = await get_user_capsules_stats(db, current_user.id)
    return CapsuleStatsResponse(
        items=stats_list,
        total_capsules=total,
    )


@router.get(
    "/top-liked",
    response_model=CapsuleStatsResponse,
    responses={
        401: {"model": ErrorResponse},
    },
)
async def get_top_liked_capsules_endpoint(
    limit: int = Query(3, ge=1, le=10, description="Number of top-liked capsules to return"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CapsuleStatsResponse:
    """Get top-liked capsules owned by current user, sorted by likes_count descending."""
    from sqlalchemy import desc

    # Query user's capsules (excluding deleted), ordered by likes_count descending
    result = await db.execute(
        select(Capsule)
        .where(
            Capsule.creator_id == current_user.id,
            Capsule.is_deleted == False
        )
        .order_by(desc(Capsule.likes_count))
        .limit(limit)
    )
    capsules = result.scalars().all()

    # Build stats list for the top-liked capsules
    stats_list = []
    for capsule in capsules:
        # Get last viewed_at for this capsule
        view_result = await db.execute(
            select(CapsuleView.viewed_at)
            .where(CapsuleView.capsule_id == capsule.id)
            .order_by(CapsuleView.viewed_at.desc())
            .limit(1)
        )
        last_viewed = view_result.scalar_one_or_none()

        stats_list.append(
            CapsuleStats(
                capsule_id=capsule.id,
                title=capsule.title,
                views_count=capsule.views_count,
                likes_count=capsule.likes_count,
                unlocks_count=capsule.unlocks_count,
                last_viewed_at=last_viewed,
            )
        )

    return CapsuleStatsResponse(
        items=stats_list,
        total_capsules=len(stats_list),
    )


@router.get(
    "/{capsule_id}",
    response_model=CapsuleResponse,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
    },
)
async def get_capsule_endpoint(
    capsule_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CapsuleResponse:
    """Get a single capsule by ID.

    Visibility rules per FRND-01, FRND-02, D-24:
    - Owner can always view
    - Public capsules: anyone can view (view tracking applies)
    - Friends capsules: owner and accepted friends can view
    - Private capsules: owner and bookmarked users can view (D-24)
    """
    capsule = await get_capsule_by_id(db, capsule_id)
    if not capsule:
        raise HTTPException(
            status_code=404,
            detail=ErrorResponse(
                detail="Capsule not found",
                code="CAPSULE_NOT_FOUND",
            ).model_dump(),
        )

    is_owner = await verify_ownership(capsule, current_user.id)

    # Owner can always view
    if is_owner:
        return await _build_response(capsule, db)

    # Non-owner access based on visibility
    if capsule.visibility == Visibility.public:
        # Public capsules: anyone can view with view tracking
        await record_view(db, current_user.id, capsule_id)
        await db.refresh(capsule)
        return await _build_response(capsule, db)

    if capsule.visibility == Visibility.friends:
        # Friends capsules: check if user is a friend of creator
        is_friend = await _is_friend_of(db, current_user.id, capsule.creator_id)
        if is_friend:
            await record_view(db, current_user.id, capsule_id)
            await db.refresh(capsule)
            return await _build_response(capsule, db)
        raise HTTPException(
            status_code=403,
            detail=ErrorResponse(
                detail="Only friends can view this capsule",
                code="NOT_FRIEND",
            ).model_dump(),
        )

    if capsule.visibility == Visibility.private:
        # Private capsules: check if user has bookmarked (D-24)
        has_bookmark = await _has_bookmarked(db, current_user.id, capsule_id)
        if has_bookmark:
            await record_view(db, current_user.id, capsule_id)
            await db.refresh(capsule)
            return await _build_response(capsule, db)
        raise HTTPException(
            status_code=403,
            detail=ErrorResponse(
                detail="Not authorized to view this capsule",
                code="NOT_OWNER",
            ).model_dump(),
        )

    # Default: forbidden
    raise HTTPException(
        status_code=403,
        detail=ErrorResponse(
            detail="Not authorized to view this capsule",
            code="NOT_OWNER",
        ).model_dump(),
    )


@router.patch(
    "/{capsule_id}",
    response_model=CapsuleResponse,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
    },
)
async def update_capsule_endpoint(
    capsule_id: int,
    body: CapsuleUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CapsuleResponse:
    """Update capsule content. Per D-17: only before unlock. Per D-19: 403 if unlocked."""
    capsule = await get_capsule_by_id(db, capsule_id)
    if not capsule:
        raise HTTPException(
            status_code=404,
            detail=ErrorResponse(
                detail="Capsule not found",
                code="CAPSULE_NOT_FOUND",
            ).model_dump(),
        )

    # Verify ownership (security check)
    if not await verify_ownership(capsule, current_user.id):
        raise HTTPException(
            status_code=403,
            detail=ErrorResponse(
                detail="Not authorized to modify this capsule",
                code="NOT_OWNER",
            ).model_dump(),
        )

    # Verify editable - per D-17, D-18, D-19
    if not await verify_editable(capsule):
        raise HTTPException(
            status_code=403,
            detail=ErrorResponse(
                detail="Cannot edit unlocked capsule",
                code="CAPSULE_UNLOCKED",
            ).model_dump(),
        )

    # Update capsule
    updated = await update_capsule(db, capsule, body)
    return await _build_response(updated, db)


@router.post(
    "/{capsule_id}/publish",
    response_model=CapsuleResponse,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        400: {"model": ErrorResponse},
    },
)
async def publish_capsule_endpoint(
    capsule_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CapsuleResponse:
    """Publish a draft capsule. Per D-03, D-06: immediate draft -> published transition."""
    capsule = await get_capsule_by_id(db, capsule_id)
    if not capsule:
        raise HTTPException(
            status_code=404,
            detail=ErrorResponse(
                detail="Capsule not found",
                code="CAPSULE_NOT_FOUND",
            ).model_dump(),
        )

    # Verify ownership
    if not await verify_ownership(capsule, current_user.id):
        raise HTTPException(
            status_code=403,
            detail=ErrorResponse(
                detail="Not authorized to publish this capsule",
                code="NOT_OWNER",
            ).model_dump(),
        )

    # Verify it's a draft
    if capsule.status != CapsuleStatus.draft:
        raise HTTPException(
            status_code=400,
            detail=ErrorResponse(
                detail=f"Cannot publish capsule with status '{capsule.status.value}'",
                code="INVALID_STATUS",
            ).model_dump(),
        )

    # Publish
    published = await publish_capsule(db, capsule)
    return await _build_response(published, db)


@router.delete(
    "/{capsule_id}",
    status_code=200,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
    },
)
async def delete_capsule_endpoint(
    capsule_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Soft delete capsule. Per D-23, D-24: sets is_deleted=True, deleted_at timestamp."""
    capsule = await get_capsule_by_id(db, capsule_id, include_deleted=True)
    if not capsule:
        raise HTTPException(
            status_code=404,
            detail=ErrorResponse(
                detail="Capsule not found",
                code="CAPSULE_NOT_FOUND",
            ).model_dump(),
        )

    # Verify ownership
    if not await verify_ownership(capsule, current_user.id):
        raise HTTPException(
            status_code=403,
            detail=ErrorResponse(
                detail="Not authorized to delete this capsule",
                code="NOT_OWNER",
            ).model_dump(),
        )

    # Check if already deleted
    if capsule.is_deleted:
        raise HTTPException(
            status_code=409,
            detail=ErrorResponse(
                detail="Capsule already deleted",
                code="ALREADY_DELETED",
            ).model_dump(),
        )

    # Soft delete
    await soft_delete_capsule(db, capsule)
    return {"detail": "Capsule deleted", "code": "CAPSULE_DELETED"}


@router.post(
    "/{capsule_id}/like",
    responses={
        401: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
    },
)
async def like_capsule_endpoint(
    capsule_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Increment capsule like count. Per D-21: immediate update.

    Note: Duplicate check and unlike functionality deferred to Phase 7 (SOCL-01).
    """
    capsule = await get_capsule_by_id(db, capsule_id)
    if not capsule:
        raise HTTPException(
            status_code=404,
            detail=ErrorResponse(
                detail="Capsule not found",
                code="CAPSULE_NOT_FOUND",
            ).model_dump(),
        )

    await increment_likes(db, capsule_id)
    stats = await get_capsule_stats(db, capsule_id)
    return {
        "capsule_id": capsule_id,
        "title": capsule.title,
        "stats": {
            "views_count": stats.views_count,
            "likes_count": stats.likes_count,
            "unlocks_count": stats.unlocks_count,
            "last_viewed_at": stats.last_viewed_at.isoformat() if stats.last_viewed_at else None,
        },
    }


async def _extract_latitude(db: AsyncSession, capsule_id: int) -> float:
    """Extract latitude from POINT geometry using ST_Y.

    PostGIS stores POINT as (longitude, latitude) - ST_Y returns latitude.
    """
    result = await db.execute(
        select(func.ST_Y(Capsule.location)).where(Capsule.id == capsule_id)
    )
    return result.scalar()


async def _extract_longitude(db: AsyncSession, capsule_id: int) -> float:
    """Extract longitude from POINT geometry using ST_X.

    PostGIS stores POINT as (longitude, latitude) - ST_X returns longitude.
    """
    result = await db.execute(
        select(func.ST_X(Capsule.location)).where(Capsule.id == capsule_id)
    )
    return result.scalar()


async def _build_response(capsule: Capsule, db: AsyncSession) -> CapsuleResponse:
    """Build response with extracted coordinates from PostGIS geometry."""
    # Extract lat/lng from POINT geometry using ST_X and ST_Y
    latitude = await _extract_latitude(db, capsule.id)
    longitude = await _extract_longitude(db, capsule.id)

    # Parse tags from JSON string (stored as string for SQLite compatibility)
    import json
    tags = None
    if capsule.tags:
        try:
            tags = json.loads(capsule.tags) if isinstance(capsule.tags, str) else capsule.tags
        except (json.JSONDecodeError, TypeError):
            tags = None

    return CapsuleResponse(
        id=capsule.id,
        title=capsule.title,
        content=capsule.content,
        latitude=latitude,
        longitude=longitude,
        elevation=capsule.elevation,
        geofence_radius=capsule.geofence_radius,
        tags=tags,
        visibility=capsule.visibility,
        unlock_type=capsule.unlock_type,
        unlock_at=capsule.unlock_at,
        status=capsule.status,
        creator_id=capsule.creator_id,
        views_count=capsule.views_count,
        likes_count=capsule.likes_count,
        unlocks_count=capsule.unlocks_count,
        created_at=capsule.created_at,
        updated_at=capsule.updated_at,
    )


async def _is_friend_of(db: AsyncSession, user_id: int, creator_id: int) -> bool:
    """Check if user_id is a confirmed friend of creator_id.

    Per FRND-01: Friendship must be accepted (not pending/rejected).
    """
    if user_id == creator_id:
        return True
    result = await db.execute(
        select(Friendship).where(
            or_(
                and_(
                    Friendship.requester_id == user_id,
                    Friendship.accepter_id == creator_id
                ),
                and_(
                    Friendship.requester_id == creator_id,
                    Friendship.accepter_id == user_id
                )
            ),
            Friendship.status == FriendshipStatus.accepted
        )
    )
    return result.scalar_one_or_none() is not None


async def _has_bookmarked(db: AsyncSession, user_id: int, capsule_id: int) -> bool:
    """Check if user has bookmarked the capsule.

    Per D-24: Bookmarked users can access private capsules.
    """
    result = await db.execute(
        select(Bookmark).where(
            Bookmark.user_id == user_id,
            Bookmark.capsule_id == capsule_id
        )
    )
    return result.scalar_one_or_none() is not None