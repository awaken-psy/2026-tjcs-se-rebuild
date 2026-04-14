"""Bookmark API endpoints for capsule collection."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.auth import get_current_user
from app.database import get_db
from app.models.bookmark import Bookmark
from app.models.capsule import Capsule, CapsuleStatus
from app.models.user import User
from app.schemas.bookmark import BookmarkCreate, BookmarkResponse

router = APIRouter(prefix="/bookmarks", tags=["bookmarks"])


@router.post(
    "",
    response_model=BookmarkResponse,
    status_code=201,
    responses={
        401: {"description": "Not authenticated"},
        404: {"description": "Capsule not found or not available"},
        409: {"description": "Already bookmarked"},
    },
)
async def create_bookmark(
    body: BookmarkCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> BookmarkResponse:
    """Bookmark a capsule. Per D-14: user collects a published/unlocked capsule."""
    # Verify capsule exists and is available for bookmarking
    result = await db.execute(
        select(Capsule).where(
            Capsule.id == body.capsule_id,
            Capsule.is_deleted == False,
            Capsule.status.in_([CapsuleStatus.published, CapsuleStatus.unlocked]),
        )
    )
    capsule = result.scalar_one_or_none()
    if not capsule:
        raise HTTPException(
            status_code=404,
            detail={"detail": "Capsule not found or not available", "code": "CAPSULE_NOT_FOUND"},
        )

    # Check if already bookmarked (UniqueConstraint handles DB-level, but return proper 409)
    existing = await db.execute(
        select(Bookmark).where(
            Bookmark.user_id == current_user.id,
            Bookmark.capsule_id == body.capsule_id,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=409,
            detail={"detail": "Already bookmarked", "code": "ALREADY_BOOKMARKED"},
        )

    bookmark = Bookmark(user_id=current_user.id, capsule_id=body.capsule_id)
    db.add(bookmark)
    await db.commit()
    await db.refresh(bookmark)
    return BookmarkResponse.model_validate(bookmark)


@router.delete(
    "/{capsule_id}",
    status_code=200,
    responses={
        401: {"description": "Not authenticated"},
        404: {"description": "Bookmark not found"},
    },
)
async def delete_bookmark(
    capsule_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Remove a bookmark. Per D-15: user un-collects a capsule."""
    result = await db.execute(
        select(Bookmark).where(
            Bookmark.user_id == current_user.id,
            Bookmark.capsule_id == capsule_id,
        )
    )
    bookmark = result.scalar_one_or_none()
    if not bookmark:
        raise HTTPException(
            status_code=404,
            detail={"detail": "Bookmark not found", "code": "BOOKMARK_NOT_FOUND"},
        )

    await db.delete(bookmark)
    await db.commit()
    return {"detail": "Bookmark removed"}


@router.get(
    "",
    responses={
        401: {"description": "Not authenticated"},
    },
)
async def list_bookmarks(
    page: int = Query(1, ge=1, le=100, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """List user's bookmarked capsules with pagination."""
    offset = (page - 1) * page_size

    # Count total
    from sqlalchemy import func

    count_result = await db.execute(
        select(func.count(Bookmark.id)).where(Bookmark.user_id == current_user.id)
    )
    total = count_result.scalar() or 0

    # Fetch page
    result = await db.execute(
        select(Bookmark)
        .where(Bookmark.user_id == current_user.id)
        .order_by(Bookmark.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    items = result.scalars().all()

    return {
        "items": [BookmarkResponse.model_validate(b) for b in items],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get(
    "/check/{capsule_id}",
    responses={
        401: {"description": "Not authenticated"},
    },
)
async def check_bookmark(
    capsule_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Check if current user has bookmarked a capsule."""
    result = await db.execute(
        select(Bookmark).where(
            Bookmark.user_id == current_user.id,
            Bookmark.capsule_id == capsule_id,
        )
    )
    bookmark = result.scalar_one_or_none()
    return {"bookmarked": bookmark is not None}
