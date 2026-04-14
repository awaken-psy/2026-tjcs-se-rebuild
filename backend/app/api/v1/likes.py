"""Like API endpoints for capsule likes (toggle behavior)."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.auth import get_current_user
from app.database import get_db
from app.models.capsule import Capsule, CapsuleStatus, Visibility
from app.models.like import Like
from app.models.user import User
from app.schemas.like import LikeToggleResponse

router = APIRouter(prefix="/likes", tags=["likes"])


@router.post(
    "/{capsule_id}",
    response_model=LikeToggleResponse,
    status_code=200,
    responses={
        401: {"description": "Not authenticated"},
        404: {"description": "Capsule not found or not available"},
    },
)
async def toggle_like(
    capsule_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> LikeToggleResponse:
    """Toggle like on a capsule.

    Per D-04: Only count is returned, no user list.
    Per D-11: Creator can like their own capsule.

    - If not liked: create like, increment count
    - If already liked: delete like, decrement count
    """
    # Verify capsule exists and is available for liking
    result = await db.execute(
        select(Capsule).where(
            Capsule.id == capsule_id,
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

    # Check visibility: public or friends (friends check added in Plan 05)
    if capsule.visibility == Visibility.private and capsule.creator_id != current_user.id:
        raise HTTPException(
            status_code=404,
            detail={"detail": "Capsule not found or not available", "code": "CAPSULE_NOT_FOUND"},
        )

    # Check if already liked
    existing_result = await db.execute(
        select(Like).where(
            Like.user_id == current_user.id,
            Like.capsule_id == capsule_id,
        )
    )
    existing_like = existing_result.scalar_one_or_none()

    if existing_like:
        # Unlike: delete like, decrement count atomically
        await db.delete(existing_like)
        await db.execute(
            update(Capsule)
            .where(Capsule.id == capsule_id)
            .values(likes_count=Capsule.likes_count - 1)
        )
        await db.commit()

        # Fetch updated count
        await db.refresh(capsule)
        return LikeToggleResponse(liked=False, likes_count=max(0, capsule.likes_count))
    else:
        # Like: create like, increment count atomically
        new_like = Like(user_id=current_user.id, capsule_id=capsule_id)
        db.add(new_like)
        await db.execute(
            update(Capsule)
            .where(Capsule.id == capsule_id)
            .values(likes_count=Capsule.likes_count + 1)
        )
        await db.commit()

        # Fetch updated count
        await db.refresh(capsule)
        return LikeToggleResponse(liked=True, likes_count=capsule.likes_count)
