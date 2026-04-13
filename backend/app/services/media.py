"""Media business logic service for capsule image management.

Per D-02, D-05, D-14, D-15, D-17, D-19, D-20:
- Verify uploads via MinIO stat_object before creating MediaRef
- Enforce 5MB file size limit
- Restrict to image/jpeg and image/png only
- Delete from MinIO and database on media removal
- Support batch reordering of media items
"""

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.media_ref import MediaRef
from app.models.capsule import Capsule
from app.services.minio import get_minio_service

# Constants (per D-15)
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB per D-02, D-15
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png"}


async def create_media_ref(
    db: AsyncSession,
    capsule_id: int,
    object_key: str,
    user_id: int,
) -> MediaRef:
    """Create a MediaRef after verifying the uploaded file in MinIO.

    Per D-02: Verify file exists via stat_object before creating MediaRef.
    Per D-14: Enforce size <= 5MB.
    Per D-15: Restrict content_type to image/jpeg and image/png.

    Args:
        db: Database session.
        capsule_id: ID of the capsule to attach media to.
        object_key: MinIO object key for the uploaded file.
        user_id: ID of the user creating the media ref.

    Returns:
        Created MediaRef instance.

    Raises:
        ValueError: If file not found, too large, invalid type, or unauthorized.
    """
    # Get capsule and verify ownership
    capsule = await get_capsule_by_id(db, capsule_id, include_deleted=True)
    if not capsule:
        raise ValueError("Capsule not found")

    if capsule.creator_id != user_id:
        raise ValueError("Not authorized to add media to this capsule")

    # Verify file exists and get metadata (per D-02)
    minio_service = get_minio_service()
    stat = await minio_service.stat_object(object_key)
    if not stat:
        raise ValueError("File not found in storage")

    # Validate size (per D-14, D-15)
    if stat.size > MAX_FILE_SIZE:
        raise ValueError(f"File exceeds maximum size of {MAX_FILE_SIZE} bytes")

    # Validate content type (per D-15)
    if stat.content_type not in ALLOWED_CONTENT_TYPES:
        raise ValueError(f"Invalid content type: {stat.content_type}. Allowed: {ALLOWED_CONTENT_TYPES}")

    # Get next order value
    next_order = await get_next_order(db, capsule_id)

    # Create MediaRef with metadata
    media_ref = MediaRef(
        capsule_id=capsule_id,
        object_key=object_key,
        content_type=stat.content_type,
        size=stat.size,
        order=next_order,
    )
    db.add(media_ref)
    await db.commit()
    await db.refresh(media_ref)
    return media_ref


async def get_media_by_capsule(db: AsyncSession, capsule_id: int) -> list[MediaRef]:
    """Get all media items for a capsule, ordered by order field.

    Args:
        db: Database session.
        capsule_id: ID of the capsule.

    Returns:
        List of MediaRef instances ordered by order ascending.
    """
    result = await db.execute(
        select(MediaRef)
        .where(MediaRef.capsule_id == capsule_id)
        .order_by(MediaRef.order)
    )
    return list(result.scalars().all())


async def get_media_by_id(db: AsyncSession, media_id: int) -> MediaRef | None:
    """Get a single media item by ID.

    Args:
        db: Database session.
        media_id: ID of the media item.

    Returns:
        MediaRef if found, None otherwise.
    """
    result = await db.execute(
        select(MediaRef).where(MediaRef.id == media_id)
    )
    return result.scalar_one_or_none()


async def delete_media(db: AsyncSession, media: MediaRef) -> bool:
    """Delete a media item from MinIO and database.

    Per D-17: Delete from MinIO + delete MediaRef record.

    Args:
        db: Database session.
        media: MediaRef instance to delete.

    Returns:
        True on success.
    """
    # Delete from MinIO
    minio_service = get_minio_service()
    await minio_service.remove_object(media.object_key)

    # Delete from database
    await db.delete(media)
    await db.commit()
    return True


async def reorder_media(
    db: AsyncSession,
    capsule_id: int,
    media_ids: list[int],
) -> list[MediaRef]:
    """Reorder media items within a capsule.

    Per D-20: Accept ordered list [3, 1, 2] and update order fields.
    Only updates media items belonging to the specified capsule.

    Args:
        db: Database session.
        capsule_id: ID of the capsule.
        media_ids: Ordered list of media IDs.

    Returns:
        Updated list of MediaRef instances in new order.
    """
    updated_media = []

    for index, media_id in enumerate(media_ids):
        media = await get_media_by_id(db, media_id)
        if not media:
            raise ValueError(f"Media with ID {media_id} not found")

        if media.capsule_id != capsule_id:
            raise ValueError(f"Media {media_id} does not belong to capsule {capsule_id}")

        media.order = index
        updated_media.append(media)

    await db.commit()
    return updated_media


async def get_next_order(db: AsyncSession, capsule_id: int) -> int:
    """Get the next order value for a new media item in a capsule.

    Args:
        db: Database session.
        capsule_id: ID of the capsule.

    Returns:
        Next order value (count of existing media).
    """
    result = await db.execute(
        select(func.count())
        .select_from(MediaRef)
        .where(MediaRef.capsule_id == capsule_id)
    )
    count = result.scalar_one()
    return count


async def verify_media_ownership(
    media: MediaRef,
    user_id: int,
    db: AsyncSession,
) -> bool:
    """Verify that the user owns the capsule containing this media.

    Args:
        media: MediaRef instance.
        user_id: ID of the user to check.
        db: Database session.

    Returns:
        True if user owns the capsule, False otherwise.
    """
    capsule = await get_capsule_by_id(db, media.capsule_id)
    if not capsule:
        return False
    return capsule.creator_id == user_id


async def get_capsule_by_id(
    db: AsyncSession,
    capsule_id: int,
    include_deleted: bool = False,
) -> Capsule | None:
    """Get a capsule by ID.

    Args:
        db: Database session.
        capsule_id: ID of the capsule.
        include_deleted: Whether to include soft-deleted capsules.

    Returns:
        Capsule if found, None otherwise.
    """
    query = select(Capsule).where(Capsule.id == capsule_id)

    if not include_deleted:
        query = query.where(Capsule.is_deleted == False)

    result = await db.execute(query)
    return result.scalar_one_or_none()