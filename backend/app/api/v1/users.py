"""User profile and public profile endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.auth import get_current_user, require_role
from app.database import get_db
from app.models.user import User, UserRole
from app.schemas.user import ErrorResponse, ProfileUpdate, UserPrivate, UserPublic, UserResponse

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/search")
async def search_users(
    query: str = Query(..., min_length=1, description="Search query for display_name"),
    page: int = Query(1, ge=1, le=100, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page (D-21)"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Search users by display_name.

    Per D-13: search user nickname.
    Per T-07-18: Only display_name searchable, not email (security).
    Per T-07-19: Query validated for length.
    Excludes current user from results.
    """
    # Build search query - case-insensitive partial match
    stmt = select(User).where(
        User.id != current_user.id,
        User.display_name.ilike(f"%{query}%"),
    ).order_by(User.display_name)

    # Get total count
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    # Paginate
    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)

    result = await db.execute(stmt)
    users = result.scalars().all()

    return {
        "items": [
            {
                "id": u.id,
                "email": u.email,
                "display_name": u.display_name,
                "avatar_url": u.avatar_url,
                "role": u.role.value,
                "created_at": u.created_at.isoformat(),
            }
            for u in users
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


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


@router.get("/{user_id}/capsules")
async def list_user_capsules(
    user_id: int,
    page: int = Query(1, ge=1, le=100),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """List a user's capsules visible to the current user (public + friends-only if friends)."""
    from app.api.v1.capsules import _build_response, _is_friend_of
    from app.services.capsule import get_capsules_by_user

    target = await db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found")

    is_owner = user_id == current_user.id
    friend = await _is_friend_of(db, current_user.id, user_id)

    capsules, _ = await get_capsules_by_user(
        db, user_id, status=None, visibility=None, include_deleted=False,
        offset=(page - 1) * page_size, limit=page_size,
    )

    visible = []
    for c in capsules:
        if is_owner:
            visible.append(c)
        elif c.visibility.value == "public":
            visible.append(c)
        elif c.visibility.value == "friends" and friend:
            visible.append(c)

    items = [await _build_response(c, db) for c in visible]

    return {
        "items": [i.model_dump(mode="json") for i in items],
        "total": len(visible),
        "page": page,
        "page_size": page_size,
    }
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
