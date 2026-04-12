"""User profile and public profile endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.auth import get_current_user, require_role
from app.database import get_db
from app.models.user import User, UserRole
from app.schemas.user import ErrorResponse, ProfileUpdate, UserPrivate, UserPublic

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserPrivate)
async def get_own_profile(
    current_user: User = Depends(get_current_user),
) -> UserPrivate:
    """
    View own full profile.
    Per PROF-01.
    """
    return UserPrivate.model_validate(current_user)


@router.put("/me", response_model=UserPrivate)
async def update_own_profile(
    body: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserPrivate:
    """
    Edit own profile (display_name and bio).
    Per PROF-01, D-12.
    """
    # Update only provided fields
    if body.display_name is not None:
        current_user.display_name = body.display_name
    if body.bio is not None:
        current_user.bio = body.bio

    await db.commit()
    await db.refresh(current_user)

    return UserPrivate.model_validate(current_user)


@router.get("/me/stats")
async def get_own_stats(
    current_user: User = Depends(get_current_user),
) -> dict:
    """
    View own capsule statistics.
    Per PROF-02.
    """
    return {
        "capsules_created": current_user.capsules_created,
        "capsules_unlocked": current_user.capsules_unlocked,
        "capsules_collected": current_user.capsules_collected,
    }


@router.get("/{user_id}", response_model=UserPublic)
async def get_public_profile(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserPublic:
    """
    View other user's public profile.
    Per PROF-03, D-15.
    """
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(
            status_code=404,
            detail=ErrorResponse(
                detail="User not found",
                code="USER_NOT_FOUND",
            ).model_dump(),
        )

    return UserPublic.model_validate(user)


@router.get("/admin/list", dependencies=[Depends(require_role(UserRole.admin))])
async def admin_list_users(
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Admin-only: List all users.
    Per D-14.
    """
    result = await db.execute(select(User))
    users = result.scalars().all()
    return {"users": [UserPrivate.model_validate(u) for u in users]}
