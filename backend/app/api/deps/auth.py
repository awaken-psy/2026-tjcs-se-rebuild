"""Authentication dependency for protected routes."""

from typing import Callable

from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User, UserRole
from app.schemas.user import ErrorResponse
from app.services.auth import check_account_locked, decode_token


async def get_current_user(
    db: AsyncSession = Depends(get_db),
    access_token: str | None = Cookie(None),
) -> User:
    """
    Get the current authenticated user from JWT cookie.
    Raises HTTPException if not authenticated or invalid token.
    """
    if not access_token:
        raise HTTPException(
            status_code=401,
            detail="Not authenticated",
        )

    payload = decode_token(access_token)
    if not payload:
        raise HTTPException(
            status_code=401,
            detail="Invalid token",
        )

    if payload.get("type") != "access":
        raise HTTPException(
            status_code=401,
            detail="Invalid token type",
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=401,
            detail="Invalid token payload",
        )

    user = await db.get(User, int(user_id))
    if not user or not user.is_active:
        raise HTTPException(
            status_code=401,
            detail="User not found or inactive",
        )

    # Check if account is locked (D-08)
    if await check_account_locked(user):
        raise HTTPException(
            status_code=401,
            detail="Account locked",
        )

    return user


def require_role(required_role: UserRole) -> Callable:
    """
    Factory for role-checking dependency.
    Per D-14: simple role check via role field.

    Admin role implicitly passes all role checks.
    """
    async def role_checker(user: User = Depends(get_current_user)) -> User:
        if user.role != required_role and user.role != UserRole.admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires {required_role.value} role",
            )
        return user
    return role_checker
