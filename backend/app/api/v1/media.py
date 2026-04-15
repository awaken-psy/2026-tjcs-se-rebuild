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
from app.models.media_ref import MediaRef
from app.models.user import User
from app.models.capsule import Capsule, Visibility
from app.models.friendship import Friendship, FriendshipStatus
from sqlalchemy import select, or_, and_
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
from app.services.rate_limit import enforce_rate_limit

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
    # Enforce rate limit (per D-26: 20 requests/minute per user)
    enforce_rate_limit(current_user.id, limit=20, window=60)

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


# --- Pydantic model for media URL response ---
from pydantic import BaseModel


class MediaUrlResponse(BaseModel):
    """Response schema for presigned GET URL."""
    url: str
    expires_at: datetime


# --- Access control helper (per D-10, D-11, D-12) ---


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


async def check_media_access(media: MediaRef, user: User, db: AsyncSession) -> bool:
    """Check if user has access to view a media item.

    Per D-10: Public capsules - any logged-in user.
    Per D-11: Owner always has access.
    Per D-12: Friends-only - friend check per FRND-01.
    """
    capsule = await get_capsule_by_id(db, media.capsule_id)
    if not capsule:
        return False

    # Owner always has access (D-11)
    if capsule.creator_id == user.id:
        return True

    # Public capsule: any logged-in user (D-10)
    if capsule.visibility == Visibility.public:
        return True

    # Friends-only: check friendship (FRND-01)
    if capsule.visibility == Visibility.friends:
        return await _is_friend_of(db, user.id, capsule.creator_id)

    # Private: only owner
    return False


# --- List endpoint ---


@router.get(
    "/capsules/{capsule_id}",
    response_model=MediaListResponse,
    responses={
        404: {"model": ErrorResponse, "description": "Capsule not found"},
        403: {"model": ErrorResponse, "description": "Not authorized"},
    },
)
async def list_media(
    capsule_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MediaListResponse:
    """List all media for a capsule.

    Per D-04: List all media for a capsule.
    Owner can always list media. Non-owner access based on visibility:
    - Public: accessible to all logged-in users
    - Friends-only: accessible to confirmed friends only (per FRND-01)
    - Private: only owner

    Args:
        capsule_id: ID of the capsule.
        current_user: Authenticated user.
        db: Database session.

    Returns:
        MediaListResponse with ordered items and total count.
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

    # Check access control based on capsule visibility and friendship status
    is_owner = await verify_ownership(capsule, current_user.id)

    if not is_owner:
        if capsule.visibility == Visibility.public:
            # Public capsules are accessible to all logged-in users
            pass
        elif capsule.visibility == Visibility.friends:
            # Friends-only: check if user is a confirmed friend
            is_friend = await _is_friend_of(db, current_user.id, capsule.creator_id)
            if not is_friend:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=ErrorResponse(
                        detail="Not authorized to view media for this capsule",
                        code="NOT_FRIEND",
                    ).model_dump(),
                )
        else:
            # Private: only owner can access
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=ErrorResponse(
                    detail="Not authorized to view media for this capsule",
                    code="NOT_OWNER",
                ).model_dump(),
            )

    # Get ordered media list
    media_items = await get_media_by_capsule(db, capsule_id)

    items = [
        MediaResponse(
            id=m.id,
            capsule_id=m.capsule_id,
            object_key=m.object_key,
            content_type=m.content_type,
            size=m.size,
            order=m.order,
            created_at=m.created_at,
        )
        for m in media_items
    ]

    return MediaListResponse(items=items, total=len(items))


# --- Delete endpoint ---


@router.delete(
    "/{media_id}",
    responses={
        403: {"model": ErrorResponse, "description": "Not media owner"},
        404: {"model": ErrorResponse, "description": "Media not found"},
    },
)
async def delete_media_endpoint(
    media_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Delete a media item from MinIO and database.

    Per D-17: Delete from MinIO + delete MediaRef record.
    Only the capsule owner can delete media.

    Args:
        media_id: ID of the media item to delete.
        current_user: Authenticated user.
        db: Database session.

    Returns:
        Success message.
    """
    # Get media item
    media = await get_media_by_id(db, media_id)
    if not media:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorResponse(
                detail="Media not found",
                code="MEDIA_NOT_FOUND",
            ).model_dump(),
        )

    # Verify ownership (per T-04-05)
    if not await verify_media_ownership(media, current_user.id, db):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=ErrorResponse(
                detail="Not authorized to delete this media",
                code="NOT_OWNER",
            ).model_dump(),
        )

    # Delete from MinIO + database
    await delete_media_service(db, media)

    return {"detail": "Media deleted", "code": "MEDIA_DELETED"}


# --- Get URL endpoint ---


@router.get(
    "/{media_id}/url",
    response_model=MediaUrlResponse,
    responses={
        403: {"model": ErrorResponse, "description": "Not authorized"},
        404: {"model": ErrorResponse, "description": "Media not found"},
    },
)
async def get_media_url(
    media_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MediaUrlResponse:
    """Get presigned GET URL for viewing a media item.

    Per D-08, D-09: Get presigned GET URL for image access.
    Per D-10, D-11, D-12: Access control based on capsule visibility.

    Args:
        media_id: ID of the media item.
        current_user: Authenticated user.
        db: Database session.

    Returns:
        MediaUrlResponse with url and expires_at.
    """
    # Get media item
    media = await get_media_by_id(db, media_id)
    if not media:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorResponse(
                detail="Media not found",
                code="MEDIA_NOT_FOUND",
            ).model_dump(),
        )

    # Check access (per D-10, D-11, D-12)
    if not await check_media_access(media, current_user, db):
        # Determine appropriate error code based on capsule visibility
        capsule = await get_capsule_by_id(db, media.capsule_id)
        error_code = "NOT_OWNER"
        if capsule and capsule.visibility == Visibility.friends:
            error_code = "NOT_FRIEND"

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=ErrorResponse(
                detail="Not authorized to view this media",
                code=error_code,
            ).model_dump(),
        )

    # Generate presigned GET URL
    minio_service = get_minio_service()
    url = await minio_service.presigned_get_url(media.object_key, PRESIGN_GET_EXPIRY)
    expires_at = datetime.now(timezone.utc) + PRESIGN_GET_EXPIRY

    return MediaUrlResponse(url=url, expires_at=expires_at)


# --- Reorder endpoint ---


@router.post(
    "/reorder",
    response_model=MediaListResponse,
    responses={
        403: {"model": ErrorResponse, "description": "Not media owner"},
        400: {"model": ErrorResponse, "description": "Validation error"},
    },
)
async def reorder_media_endpoint(
    body: ReorderRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MediaListResponse:
    """Batch reorder media items.

    Per D-20: Accept ordered list and update order fields.
    Per T-04-06: Validate all media_ids belong to user's capsules.

    Args:
        body: ReorderRequest with ordered media_ids.
        current_user: Authenticated user.
        db: Database session.

    Returns:
        MediaListResponse with reordered items.
    """
    # Validate ownership of all media items first
    capsule_id = None
    for media_id in body.media_ids:
        media = await get_media_by_id(db, media_id)
        if not media:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ErrorResponse(
                    detail=f"Media with ID {media_id} not found",
                    code="MEDIA_NOT_FOUND",
                ).model_dump(),
            )

        # All media must belong to the same capsule
        if capsule_id is None:
            capsule_id = media.capsule_id
        elif media.capsule_id != capsule_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ErrorResponse(
                    detail="All media items must belong to the same capsule",
                    code="VALIDATION_ERROR",
                ).model_dump(),
            )

        # Verify ownership (per T-04-06)
        if not await verify_media_ownership(media, current_user.id, db):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=ErrorResponse(
                    detail="Not authorized to reorder this media",
                    code="NOT_OWNER",
                ).model_dump(),
            )

    # Reorder
    updated_media = await reorder_media_service(db, capsule_id, body.media_ids)

    items = [
        MediaResponse(
            id=m.id,
            capsule_id=m.capsule_id,
            object_key=m.object_key,
            content_type=m.content_type,
            size=m.size,
            order=m.order,
            created_at=m.created_at,
        )
        for m in updated_media
    ]

    return MediaListResponse(items=items, total=len(items))