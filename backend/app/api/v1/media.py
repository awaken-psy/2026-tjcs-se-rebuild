"""Media API endpoints for capsule image management.

Per D-01, D-02, D-04, D-05: Presigned URL flow for client-side image upload.
Provides endpoints for presign, confirm, list, delete, get-url, and reorder operations.
"""

from datetime import datetime, timedelta, timezone
import os

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.auth import get_current_user
from app.database import get_db
from app.models.user import User
from app.models.capsule import Capsule, Visibility
from app.schemas.media import (
    PresignRequest,
    PresignResponse,
    ConfirmUploadRequest,
    MediaResponse,
    MediaListResponse,
    ReorderRequest,
)
from app.schemas.user import ErrorResponse
from app.services.minio import get_minio_service, generate_object_key
from app.services.media import (
    create_media_ref,
    get_media_by_capsule,
    get_media_by_id,
    delete_media as delete_media_service,
    reorder_media as reorder_media_service,
    verify_media_ownership,
)
from app.services.capsule import get_capsule_by_id, verify_ownership

router = APIRouter(prefix="/media", tags=["media"])


# Constants
PRESIGN_PUT_EXPIRY = timedelta(minutes=10)  # Per D-01
PRESIGN_GET_EXPIRY = timedelta(minutes=5)   # Per D-08, D-09


@router.post(
    "/capsules/{capsule_id}/presign",
    response_model=PresignResponse,
    status_code=200,
    responses={
        404: {"model": ErrorResponse, "description": "Capsule not found"},
        403: {"model": ErrorResponse, "description": "Not capsule owner"},
    },
)
async def presign_upload(
    capsule_id: int,
    body: PresignRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PresignResponse:
    """Generate presigned PUT URL for capsule image upload.

    Per D-01, D-04: Generate presigned PUT URL for existing capsule.
    Per D-14: Object key format: capsules/{capsule_id}/{uuid}.{ext}

    Args:
        capsule_id: ID of the capsule to attach media to.
        body: PresignRequest with filename and content_type.
        current_user: Authenticated user.
        db: Database session.

    Returns:
        PresignResponse with upload_url, object_key, and expires_at.

    Raises:
        HTTPException: 404 if capsule not found, 403 if not owner.
    """
    # Verify capsule exists
    capsule = await get_capsule_by_id(db, capsule_id)
    if not capsule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorResponse(
                detail="Capsule not found",
                code="CAPSULE_NOT_FOUND",
            ).model_dump(),
        )

    # Verify user owns capsule (per T-04-05)
    if not await verify_ownership(capsule, current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=ErrorResponse(
                detail="Not authorized to add media to this capsule",
                code="NOT_OWNER",
            ).model_dump(),
        )

    # Extract extension from filename
    extension = os.path.splitext(body.filename)[1].lstrip(".") or "jpg"
    # Normalize extension
    if extension.lower() in ("jpeg", "jpg"):
        extension = "jpg"
    elif extension.lower() == "png":
        extension = "png"

    # Generate object key (per D-14)
    prefix = f"capsules/{capsule_id}"
    object_key = generate_object_key(prefix, extension)

    # Generate presigned PUT URL
    minio_service = get_minio_service()
    upload_url = await minio_service.presigned_put_url(object_key, PRESIGN_PUT_EXPIRY)

    # Calculate expiry time
    expires_at = datetime.now(timezone.utc) + PRESIGN_PUT_EXPIRY

    return PresignResponse(
        upload_url=upload_url,
        object_key=object_key,
        expires_at=expires_at,
    )


@router.post(
    "/capsules/{capsule_id}/confirm",
    response_model=MediaResponse,
    status_code=201,
    responses={
        400: {"model": ErrorResponse, "description": "Validation error"},
        403: {"model": ErrorResponse, "description": "Not capsule owner"},
        404: {"model": ErrorResponse, "description": "Capsule not found"},
    },
)
async def confirm_upload(
    capsule_id: int,
    body: ConfirmUploadRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MediaResponse:
    """Confirm upload and create MediaRef after MinIO verification.

    Per D-02: Verify upload via stat_object, create MediaRef.
    Per D-23: Clear error messages for validation failures.

    Args:
        capsule_id: ID of the capsule.
        body: ConfirmUploadRequest with object_key.
        current_user: Authenticated user.
        db: Database session.

    Returns:
        MediaResponse with created media reference.

    Raises:
        HTTPException: 400 for validation errors, 404/403 for access errors.
    """
    # Verify capsule exists
    capsule = await get_capsule_by_id(db, capsule_id)
    if not capsule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorResponse(
                detail="Capsule not found",
                code="CAPSULE_NOT_FOUND",
            ).model_dump(),
        )

    # Verify user owns capsule
    if not await verify_ownership(capsule, current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=ErrorResponse(
                detail="Not authorized to add media to this capsule",
                code="NOT_OWNER",
            ).model_dump(),
        )

    # Create MediaRef (service handles validation)
    try:
        media_ref = await create_media_ref(db, capsule_id, body.object_key, current_user.id)
    except ValueError as e:
        # Map ValueError to appropriate HTTP error codes
        error_msg = str(e)

        if "File not found in storage" in error_msg:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ErrorResponse(
                    detail="File not found in storage",
                    code="FILE_NOT_UPLOADED",
                ).model_dump(),
            )
        elif "exceeds maximum size" in error_msg:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ErrorResponse(
                    detail="File exceeds 5MB limit",
                    code="FILE_TOO_LARGE",
                ).model_dump(),
            )
        elif "Invalid content type" in error_msg:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ErrorResponse(
                    detail="Content type not allowed. Only image/jpeg and image/png are supported.",
                    code="INVALID_CONTENT_TYPE",
                ).model_dump(),
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ErrorResponse(
                    detail=error_msg,
                    code="VALIDATION_ERROR",
                ).model_dump(),
            )

    return MediaResponse(
        id=media_ref.id,
        capsule_id=media_ref.capsule_id,
        object_key=media_ref.object_key,
        content_type=media_ref.content_type,
        size=media_ref.size,
        order=media_ref.order,
        created_at=media_ref.created_at,
    )