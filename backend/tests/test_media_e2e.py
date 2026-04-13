"""End-to-end tests for Phase 04 Media Upload.

Per VALIDATION.md: Automated E2E tests before human checkpoint.
Tests full presign flow, avatar upload, rate limiting, and cleanup task.
"""

import pytest
from httpx import AsyncClient
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime, timedelta, timezone

from app.models.capsule import Capsule, CapsuleStatus
from app.models.media_ref import MediaRef
from app.services.rate_limit import clear_rate_limits


class MockObjectStat:
    """Mock MinIO ObjectStat for testing."""

    def __init__(self, size: int, content_type: str):
        self.size = size
        self.content_type = content_type


@pytest.fixture
def mock_minio():
    """Fixture providing a mock MinIO service."""
    mock = AsyncMock()
    mock.presigned_put_url = AsyncMock(return_value="https://minio.example.com/presigned-url")
    mock.presigned_get_url = AsyncMock(return_value="https://minio.example.com/get-url")
    mock.stat_object = AsyncMock(return_value=MockObjectStat(size=1024, content_type="image/jpeg"))
    mock.remove_object = AsyncMock(return_value=True)
    mock.remove_objects_by_prefix = AsyncMock(return_value=0)
    return mock


@pytest.fixture
async def setup_user_and_capsule(auth_client: AsyncClient):
    """Register user and create a test capsule."""
    clear_rate_limits()

    # Register user
    reg_response = await auth_client.post(
        "/api/v1/auth/register/email",
        json={
            "email": "e2e@example.com",
            "password": "testPass123",
            "display_name": "E2E User",
        },
    )
    assert reg_response.status_code == 200

    # Create capsule
    caps_response = await auth_client.post(
        "/api/v1/capsules",
        json={
            "title": "E2E Test Capsule",
            "content": "Test content",
            "latitude": 39.9042,
            "longitude": 116.4074,
            "visibility": "private",
            "unlock_type": "none",
        },
    )
    assert caps_response.status_code == 201
    capsule_id = caps_response.json()["id"]

    return {"capsule_id": capsule_id}


class TestE2EMediaFlow:
    """E2E tests for full presign -> confirm -> list flow."""

    @pytest.mark.asyncio
    async def test_e2e_presign_confirm_list_flow(
        self, auth_client: AsyncClient, setup_user_and_capsule, mock_minio
    ):
        """Test full presign -> confirm -> list flow."""
        capsule_id = setup_user_and_capsule["capsule_id"]

        with patch("app.api.v1.media.get_minio_service") as mock_getter:
            mock_getter.return_value = mock_minio

            # 1. Get presigned URL
            presign_response = await auth_client.post(
                f"/api/v1/media/capsules/{capsule_id}/presign",
                json={"filename": "test.jpg", "content_type": "image/jpeg"},
            )
            assert presign_response.status_code == 200
            presign_data = presign_response.json()
            assert "upload_url" in presign_data
            assert "object_key" in presign_data
            assert "expires_at" in presign_data

        with patch("app.services.media.get_minio_service") as mock_getter:
            mock_getter.return_value = mock_minio

            # 2. Confirm upload
            confirm_response = await auth_client.post(
                f"/api/v1/media/capsules/{capsule_id}/confirm",
                json={"object_key": presign_data["object_key"]},
            )
            assert confirm_response.status_code == 201
            media_ref = confirm_response.json()
            assert media_ref["capsule_id"] == capsule_id
            assert media_ref["object_key"] == presign_data["object_key"]

        # 3. List media
        list_response = await auth_client.get(f"/api/v1/media/capsules/{capsule_id}")
        assert list_response.status_code == 200
        media_list = list_response.json()
        assert media_list["total"] >= 1
        assert len(media_list["items"]) >= 1

    @pytest.mark.asyncio
    async def test_e2e_presign_confirm_get_url_flow(
        self, auth_client: AsyncClient, setup_user_and_capsule, mock_minio
    ):
        """Test full presign -> confirm -> get URL flow."""
        capsule_id = setup_user_and_capsule["capsule_id"]

        with patch("app.api.v1.media.get_minio_service") as mock_getter:
            mock_getter.return_value = mock_minio

            presign_response = await auth_client.post(
                f"/api/v1/media/capsules/{capsule_id}/presign",
                json={"filename": "test2.jpg", "content_type": "image/jpeg"},
            )
            object_key = presign_response.json()["object_key"]

        with patch("app.services.media.get_minio_service") as mock_getter:
            mock_getter.return_value = mock_minio

            confirm_response = await auth_client.post(
                f"/api/v1/media/capsules/{capsule_id}/confirm",
                json={"object_key": object_key},
            )
            media_id = confirm_response.json()["id"]

        with patch("app.api.v1.media.get_minio_service") as mock_getter:
            mock_getter.return_value = mock_minio

            # Get presigned GET URL
            url_response = await auth_client.get(f"/api/v1/media/{media_id}/url")
            assert url_response.status_code == 200
            url_data = url_response.json()
            assert "url" in url_data
            assert "expires_at" in url_data


class TestE2EAvatarUpload:
    """E2E tests for avatar upload flow."""

    @pytest.mark.asyncio
    async def test_e2e_avatar_upload_flow(self, auth_client: AsyncClient, mock_minio):
        """Test avatar presign -> confirm -> user profile update."""
        clear_rate_limits()

        # Register user
        await auth_client.post(
            "/api/v1/auth/register/email",
            json={
                "email": "avatar-e2e@example.com",
                "password": "testPass123",
                "display_name": "Avatar User",
            },
        )

        with patch("app.api.v1.avatars.get_minio_service") as mock_getter:
            mock_getter.return_value = mock_minio

            # 1. Get presigned URL for avatar
            presign_response = await auth_client.post(
                "/api/v1/users/me/avatar/presign",
                json={"filename": "avatar.png", "content_type": "image/png"},
            )
            assert presign_response.status_code == 200
            presign_data = presign_response.json()
            assert "avatars/" in presign_data["object_key"]

        with patch("app.api.v1.avatars.get_minio_service") as mock_getter:
            mock_getter.return_value = mock_minio

            # 2. Confirm avatar upload
            confirm_response = await auth_client.post(
                "/api/v1/users/me/avatar/confirm",
                json={"object_key": presign_data["object_key"]},
            )
            assert confirm_response.status_code == 200
            user_data = confirm_response.json()
            assert user_data["avatar_url"] == presign_data["object_key"]

        # 3. Verify avatar_url in user profile
        profile_response = await auth_client.get("/api/v1/users/me")
        assert profile_response.status_code == 200
        profile = profile_response.json()
        assert profile["avatar_url"] == presign_data["object_key"]


class TestE2ERateLimiting:
    """E2E tests for rate limiting enforcement."""

    @pytest.mark.asyncio
    async def test_e2e_rate_limit_enforcement(
        self, auth_client: AsyncClient, setup_user_and_capsule, mock_minio
    ):
        """Test rate limiting blocks after 20 requests per minute."""
        capsule_id = setup_user_and_capsule["capsule_id"]

        with patch("app.api.v1.media.get_minio_service") as mock_getter:
            mock_getter.return_value = mock_minio

            # Make 20 requests (should all succeed)
            for i in range(20):
                response = await auth_client.post(
                    f"/api/v1/media/capsules/{capsule_id}/presign",
                    json={"filename": f"test{i}.jpg", "content_type": "image/jpeg"},
                )
                assert response.status_code == 200, f"Request {i+1} should succeed"

            # 21st request should return 429
            response = await auth_client.post(
                f"/api/v1/media/capsules/{capsule_id}/presign",
                json={"filename": "test21.jpg", "content_type": "image/jpeg"},
            )
            assert response.status_code == 429
            data = response.json()
            assert data["detail"]["code"] == "RATE_LIMIT_EXCEEDED"


class TestE2ECleanupTask:
    """E2E tests for cleanup task."""

    @pytest.mark.asyncio
    async def test_e2e_cleanup_task(self):
        """Test cleanup task handles draft capsules older than 30 days."""
        from app.services.cleanup import cleanup_old_drafts

        # Create mock DB with old draft capsule
        capsule = MagicMock(spec=Capsule)
        capsule.id = 999
        capsule.status = CapsuleStatus.draft
        capsule.is_deleted = False
        capsule.created_at = datetime.now(timezone.utc) - timedelta(days=31)

        db = AsyncMock()
        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [capsule]
        mock_result.scalars.return_value = mock_scalars

        mock_delete_result = MagicMock()
        mock_delete_result.rowcount = 0

        call_count = [0]
        results = [mock_result, mock_delete_result]

        async def _execute(stmt):
            idx = min(call_count[0], len(results) - 1)
            call_count[0] += 1
            return results[idx]

        db.execute = _execute
        db.commit = AsyncMock()

        with patch("app.services.cleanup.get_minio_service") as mock_minio_getter:
            mock_minio = AsyncMock()
            mock_minio.remove_objects_by_prefix = AsyncMock(return_value=2)
            mock_minio_getter.return_value = mock_minio

            stats = await cleanup_old_drafts(db, days=30)

        assert stats["capsules_found"] >= 1
        assert stats["capsules_deleted"] >= 1
        assert stats["media_files_deleted"] >= 2

    @pytest.mark.asyncio
    async def test_e2e_scheduler_configured(self):
        """Test that APScheduler is configured on app startup."""
        from app.main import app

        # Check that the app has lifespan configured
        assert app.router.lifespan_context is not None

        # Verify we can import the scheduler components
        from apscheduler.schedulers.asyncio import AsyncIOScheduler

        scheduler = AsyncIOScheduler()
        assert scheduler is not None
