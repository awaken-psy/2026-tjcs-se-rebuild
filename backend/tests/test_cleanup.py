"""Tests for cleanup service.

Per D-27: cleanup_old_drafts finds and removes draft capsules > 30 days.
Per D-28: Cleanup deletes MinIO files and MediaRef records.
Per D-06: Cascade delete - MinIO files deleted on capsule deletion.
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.capsule import Capsule, CapsuleStatus
from app.models.media_ref import MediaRef


def _make_capsule(
    capsule_id: int = 1,
    status: CapsuleStatus = CapsuleStatus.draft,
    days_old: int = 0,
    is_deleted: bool = False,
) -> Capsule:
    """Helper to create a mock Capsule instance with configurable attributes."""
    capsule = MagicMock(spec=Capsule)
    capsule.id = capsule_id
    capsule.status = status
    capsule.is_deleted = is_deleted
    capsule.deleted_at = None
    capsule.created_at = datetime.now(timezone.utc) - timedelta(days=days_old)
    return capsule


def _make_mock_db(scalars_result=None, rowcount=0) -> AsyncMock:
    """Helper to create a mock AsyncSession."""
    db = AsyncMock(spec=AsyncSession)

    # Mock execute result
    mock_result = MagicMock()
    if scalars_result is not None:
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = scalars_result
        mock_result.scalars.return_value = mock_scalars
    db.execute = AsyncMock(return_value=mock_result)

    # Mock delete result rowcount
    mock_delete_result = MagicMock()
    mock_delete_result.rowcount = rowcount

    # Make execute return different results based on call order
    call_count = [0]
    results = [mock_result, mock_delete_result]

    async def _execute(stmt):
        idx = min(call_count[0], len(results) - 1)
        call_count[0] += 1
        return results[idx]

    db.execute = _execute
    db.commit = AsyncMock()
    return db


class TestCleanupOldDrafts:
    """Tests for cleanup_old_drafts function."""

    @pytest.mark.asyncio
    async def test_cleanup_old_drafts_finds_old_capsules(self):
        """cleanup_old_drafts finds draft capsules older than 30 days."""
        from app.services.cleanup import cleanup_old_drafts

        old_capsule = _make_capsule(days_old=31, status=CapsuleStatus.draft)
        db = _make_mock_db(scalars_result=[old_capsule], rowcount=0)

        with patch("app.services.cleanup.get_minio_service") as mock_minio_getter:
            mock_minio = AsyncMock()
            mock_minio.remove_objects_by_prefix = AsyncMock(return_value=0)
            mock_minio_getter.return_value = mock_minio

            stats = await cleanup_old_drafts(db, days=30)

        assert stats["capsules_found"] == 1
        assert stats["capsules_deleted"] == 1

    @pytest.mark.asyncio
    async def test_cleanup_old_drafts_empty_when_no_capsules(self):
        """cleanup_old_drafts returns zero stats when no capsules found."""
        from app.services.cleanup import cleanup_old_drafts

        db = _make_mock_db(scalars_result=[], rowcount=0)

        with patch("app.services.cleanup.get_minio_service") as mock_minio_getter:
            mock_minio = AsyncMock()
            mock_minio.remove_objects_by_prefix = AsyncMock(return_value=0)
            mock_minio_getter.return_value = mock_minio

            stats = await cleanup_old_drafts(db, days=30)

        assert stats["capsules_found"] == 0
        assert stats["capsules_deleted"] == 0
        assert stats["media_files_deleted"] == 0
        assert stats["media_refs_deleted"] == 0

    @pytest.mark.asyncio
    async def test_cleanup_old_drafts_deletes_minio_files(self):
        """cleanup_old_drafts deletes MinIO files for old drafts."""
        from app.services.cleanup import cleanup_old_drafts

        old_capsule = _make_capsule(capsule_id=42, days_old=31)
        db = _make_mock_db(scalars_result=[old_capsule], rowcount=0)

        with patch("app.services.cleanup.get_minio_service") as mock_minio_getter:
            mock_minio = AsyncMock()
            mock_minio.remove_objects_by_prefix = AsyncMock(return_value=3)
            mock_minio_getter.return_value = mock_minio

            stats = await cleanup_old_drafts(db, days=30)

        assert stats["media_files_deleted"] == 3
        mock_minio.remove_objects_by_prefix.assert_called_once()
        call_args = mock_minio.remove_objects_by_prefix.call_args[0][0]
        assert call_args == "capsules/42/"

    @pytest.mark.asyncio
    async def test_cleanup_old_drafts_deletes_media_refs(self):
        """cleanup_old_drafts deletes MediaRef records for old drafts."""
        from app.services.cleanup import cleanup_old_drafts

        old_capsule = _make_capsule(capsule_id=10, days_old=31)
        db = _make_mock_db(scalars_result=[old_capsule], rowcount=2)

        with patch("app.services.cleanup.get_minio_service") as mock_minio_getter:
            mock_minio = AsyncMock()
            mock_minio.remove_objects_by_prefix = AsyncMock(return_value=0)
            mock_minio_getter.return_value = mock_minio

            stats = await cleanup_old_drafts(db, days=30)

        assert stats["media_refs_deleted"] == 2

    @pytest.mark.asyncio
    async def test_cleanup_old_drafts_soft_deletes_capsules(self):
        """cleanup_old_drafts sets is_deleted=True on old draft capsules."""
        from app.services.cleanup import cleanup_old_drafts

        old_capsule = _make_capsule(days_old=31)
        db = _make_mock_db(scalars_result=[old_capsule], rowcount=0)

        with patch("app.services.cleanup.get_minio_service") as mock_minio_getter:
            mock_minio = AsyncMock()
            mock_minio.remove_objects_by_prefix = AsyncMock(return_value=0)
            mock_minio_getter.return_value = mock_minio

            await cleanup_old_drafts(db, days=30)

        assert old_capsule.is_deleted is True
        assert old_capsule.deleted_at is not None

    @pytest.mark.asyncio
    async def test_cleanup_old_drafts_handles_minio_error_gracefully(self):
        """cleanup_old_drafts continues if MinIO deletion fails for one capsule."""
        from app.services.cleanup import cleanup_old_drafts

        capsule1 = _make_capsule(capsule_id=1, days_old=31)
        capsule2 = _make_capsule(capsule_id=2, days_old=31)
        db = _make_mock_db(scalars_result=[capsule1, capsule2], rowcount=0)

        with patch("app.services.cleanup.get_minio_service") as mock_minio_getter:
            mock_minio = AsyncMock()
            # First call fails, second succeeds
            mock_minio.remove_objects_by_prefix = AsyncMock(
                side_effect=[Exception("MinIO down"), 2]
            )
            mock_minio_getter.return_value = mock_minio

            stats = await cleanup_old_drafts(db, days=30)

        assert stats["capsules_found"] == 2
        assert stats["capsules_deleted"] == 2
        assert stats["minio_errors"] == 1
        assert stats["media_files_deleted"] == 2  # Only second succeeded

    @pytest.mark.asyncio
    async def test_cleanup_old_drafts_multiple_capsules(self):
        """cleanup_old_drafts handles multiple old draft capsules."""
        from app.services.cleanup import cleanup_old_drafts

        capsules = [
            _make_capsule(capsule_id=i, days_old=31)
            for i in range(1, 4)
        ]
        db = _make_mock_db(scalars_result=capsules, rowcount=1)

        with patch("app.services.cleanup.get_minio_service") as mock_minio_getter:
            mock_minio = AsyncMock()
            mock_minio.remove_objects_by_prefix = AsyncMock(return_value=1)
            mock_minio_getter.return_value = mock_minio

            stats = await cleanup_old_drafts(db, days=30)

        assert stats["capsules_found"] == 3
        assert stats["capsules_deleted"] == 3
        assert stats["media_files_deleted"] == 3


class TestCleanupCapsuleMedia:
    """Tests for cleanup_capsule_media function."""

    @pytest.mark.asyncio
    async def test_cleanup_capsule_media_deletes_files(self):
        """cleanup_capsule_media deletes all files for a capsule prefix."""
        from app.services.cleanup import cleanup_capsule_media

        mock_db = MagicMock(spec=AsyncSession)

        with patch("app.services.cleanup.get_minio_service") as mock_minio_getter:
            mock_minio = AsyncMock()
            mock_minio.remove_objects_by_prefix = AsyncMock(return_value=5)
            mock_minio_getter.return_value = mock_minio

            result = await cleanup_capsule_media(mock_db, capsule_id=42)

        assert result == 5
        mock_minio.remove_objects_by_prefix.assert_called_once()
        call_args = mock_minio.remove_objects_by_prefix.call_args[0][0]
        assert call_args == "capsules/42/"

    @pytest.mark.asyncio
    async def test_cleanup_capsule_media_returns_zero_when_no_files(self):
        """cleanup_capsule_media returns 0 when no files exist."""
        from app.services.cleanup import cleanup_capsule_media

        mock_db = MagicMock(spec=AsyncSession)

        with patch("app.services.cleanup.get_minio_service") as mock_minio_getter:
            mock_minio = AsyncMock()
            mock_minio.remove_objects_by_prefix = AsyncMock(return_value=0)
            mock_minio_getter.return_value = mock_minio

            result = await cleanup_capsule_media(mock_db, capsule_id=99)

        assert result == 0


class TestSoftDeleteCapsuleIntegration:
    """Tests for soft_delete_capsule calling cleanup_capsule_media."""

    @pytest.mark.asyncio
    async def test_soft_delete_capsule_calls_cleanup_media(self):
        """soft_delete_capsule calls cleanup_capsule_media to delete MinIO files."""
        from app.services.capsule import soft_delete_capsule

        capsule = _make_capsule(capsule_id=5)
        db = AsyncMock(spec=AsyncSession)
        db.commit = AsyncMock()
        db.refresh = AsyncMock()

        with patch("app.services.cleanup.cleanup_capsule_media") as mock_cleanup:
            mock_cleanup.return_value = 3

            result = await soft_delete_capsule(db, capsule)

        assert result.is_deleted is True
        assert result.deleted_at is not None
        mock_cleanup.assert_called_once()

    @pytest.mark.asyncio
    async def test_soft_delete_capsule_handles_minio_error(self):
        """soft_delete_capsule continues soft delete even if MinIO fails."""
        from app.services.capsule import soft_delete_capsule

        capsule = _make_capsule(capsule_id=6)
        db = AsyncMock(spec=AsyncSession)
        db.commit = AsyncMock()
        db.refresh = AsyncMock()

        with patch("app.services.cleanup.cleanup_capsule_media") as mock_cleanup:
            mock_cleanup.side_effect = Exception("MinIO unavailable")

            result = await soft_delete_capsule(db, capsule)

        # Soft delete should still succeed
        assert result.is_deleted is True
        assert result.deleted_at is not None
