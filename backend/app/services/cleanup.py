"""Cleanup service for orphan media files and old draft capsules.

Per D-27: Daily cleanup task removes draft capsules older than 30 days.
Per D-28: Cleanup deletes both MinIO files and MediaRef records.
Per D-06: Cascade delete - MinIO files deleted when capsule is deleted.
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.capsule import Capsule, CapsuleStatus
from app.models.media_ref import MediaRef
from app.services.minio import get_minio_service


async def cleanup_old_drafts(
    db: AsyncSession,
    days: int = 30,
) -> dict:
    """Daily cleanup task for draft capsules older than specified days.

    Per D-27: Finds draft capsules created > days ago.
    Per D-28: Deletes MinIO files + MediaRef records, soft-deletes capsule.

    Args:
        db: Database session.
        days: Number of days threshold for old drafts.

    Returns:
        Dict with cleanup statistics.
    """
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    # Find old draft capsules (per D-27)
    query = select(Capsule).where(
        Capsule.status == CapsuleStatus.draft,
        Capsule.created_at < cutoff,
        Capsule.is_deleted == False,
    )
    result = await db.execute(query)
    old_capsules = list(result.scalars().all())

    stats = {
        "capsules_found": len(old_capsules),
        "capsules_deleted": 0,
        "media_files_deleted": 0,
        "media_refs_deleted": 0,
    }

    if not old_capsules:
        return stats

    minio_service = get_minio_service()

    for capsule in old_capsules:
        # Delete MinIO files for this capsule (per D-28)
        prefix = f"capsules/{capsule.id}/"
        try:
            deleted = await minio_service.remove_objects_by_prefix(prefix)
            stats["media_files_deleted"] += deleted
        except Exception as e:
            # If MinIO is unavailable, skip file deletion but continue cleanup
            stats.setdefault("minio_errors", 0)
            stats["minio_errors"] += 1
            print(f"MinIO deletion failed for capsule {capsule.id}: {e}")

        # Delete MediaRef records (per D-28)
        ref_result = await db.execute(
            delete(MediaRef).where(MediaRef.capsule_id == capsule.id)
        )
        stats["media_refs_deleted"] += ref_result.rowcount

        # Soft-delete the capsule (per D-27, D-28)
        capsule.is_deleted = True
        capsule.deleted_at = datetime.now(timezone.utc)
        stats["capsules_deleted"] += 1

    await db.commit()
    return stats


async def cleanup_capsule_media(
    db: AsyncSession,
    capsule_id: int,
) -> int:
    """Delete all MinIO files for a capsule.

    Per D-06: Cascade delete - capsule deletion removes MinIO files.

    Args:
        db: Database session (unused but kept for API consistency).
        capsule_id: ID of the capsule whose media files should be deleted.

    Returns:
        Count of deleted files.
    """
    minio_service = get_minio_service()
    prefix = f"capsules/{capsule_id}/"
    return await minio_service.remove_objects_by_prefix(prefix)
