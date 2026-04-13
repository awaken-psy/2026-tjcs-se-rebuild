"""Avatar upload API endpoints.

Per D-13, D-14, D-15, D-16: Avatar upload using the same presigned URL flow
as capsule images. Path prefix is avatars/{user_id}/ to distinguish from
capsule media.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.auth import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.media import (
    AvatarPresignRequest,
    AvatarConfirmRequest,
    PresignResponse,
)
from app.schemas.user import ErrorResponse, UserResponse
from app.services.minio import get_minio_service
from app.services.media import (
    get_avatar_presign_url,
    confirm_avatar_upload,
)
from app.services.rate_limit import enforce_rate_limit

router = APIRouter(prefix="/users", tags=["avatars"])


@router.post(
    "/me/avatar/presign",
    response_model=PresignResponse,
    responses={401: {"model": ErrorResponse}},
)
async def presign_avatar(
    body: AvatarPresignRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PresignResponse:
    """Get presigned PUT URL for avatar upload.

    Per D-13: Reuses same presigned URL flow as capsule images.
    Per D-14: Path prefix is avatars/{user_id}/.
    """
    # Enforce rate limit (per D-26: 20 requests/minute per user)
    enforce_rate_limit(current_user.id, limit=20, window=60)

    minio_service = get_minio_service()
    upload_url, object_key, expires_at = await get_avatar_presign_url(
        user_id=current_user.id,
        content_type=body.content_type,
        minio_service=minio_service,
    )
    return PresignResponse(
        upload_url=upload_url,
        object_key=object_key,
        expires_at=expires_at,
    )


@router.post(
    "/me/avatar/confirm",
    response_model=UserResponse,
    responses={
        400: {"model": ErrorResponse},
        401: {"model": ErrorResponse},
    },
)
async def confirm_avatar(
    body: AvatarConfirmRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Confirm avatar upload and update User.avatar_url.

    Per D-16: Updates User.avatar_url field.
    Per D-15: Enforces 5MB size limit.
    """
    minio_service = get_minio_service()
    try:
        await confirm_avatar_upload(
            db=db,
            user=current_user,
            object_key=body.object_key,
            minio_service=minio_service,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorResponse(
                detail=str(e),
                code="AVATAR_VALIDATION_FAILED",
            ).model_dump(),
        )

    return UserResponse.model_validate(current_user)
