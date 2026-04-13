"""Integration tests for media API endpoints."""
import pytest
from httpx import AsyncClient
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime, timedelta, timezone

from app.models.capsule import Capsule, CapsuleStatus, Visibility
from app.models.media_ref import MediaRef


class MockObjectStat:
    """Mock MinIO ObjectStat for testing."""
    def __init__(self, size: int, content_type: str):
        self.size = size
        self.content_type = content_type


@pytest.fixture
async def test_capsule(client: AsyncClient, auth_client: AsyncClient):
    """Create a test capsule for media tests."""
    # Create capsule at a GPS location
    response = await auth_client.post(
        "/api/v1/capsules",
        json={
            "title": "Test Capsule",
            "content": "Test content",
            "latitude": 39.9042,
            "longitude": 116.4074,
            "visibility": "private",
            "unlock_type": "none",
        },
    )
    return response.json()


# Test 1: POST /capsules/{id}/media/presign returns presigned URL
@pytest.mark.asyncio
async def test_presign_capsule_image(auth_client: AsyncClient, test_capsule):
    """POST /capsules/{id}/media/presign returns presigned URL."""
    capsule_id = test_capsule["id"]

    with patch("app.api.v1.media.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.presigned_put_url = AsyncMock(
            return_value="https://minio.example.com/presigned-upload-url"
        )
        mock_minio_getter.return_value = mock_minio

        response = await auth_client.post(
            f"/api/v1/media/capsules/{capsule_id}/presign",
            json={
                "filename": "test.jpg",
                "content_type": "image/jpeg",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert "upload_url" in data
        assert "object_key" in data
        assert "expires_at" in data
        assert data["upload_url"] == "https://minio.example.com/presigned-upload-url"


# Test 2: POST /capsules/{id}/media/presign returns 404 for non-existent capsule
@pytest.mark.asyncio
async def test_presign_capsule_not_found(auth_client: AsyncClient):
    """POST /capsules/{id}/media/presign returns 404 for non-existent capsule."""
    response = await auth_client.post(
        "/api/v1/media/capsules/999/presign",
        json={
            "filename": "test.jpg",
            "content_type": "image/jpeg",
        },
    )

    assert response.status_code == 404
    data = response.json()
    assert data["detail"]["code"] == "CAPSULE_NOT_FOUND"


# Test 3: POST /capsules/{id}/media/presign returns 403 for non-owner
@pytest.mark.asyncio
async def test_presign_capsule_non_owner(auth_client: AsyncClient, test_capsule, second_auth_client: AsyncClient):
    """POST /capsules/{id}/media/presign returns 403 for non-owner."""
    capsule_id = test_capsule["id"]

    # Second user (not owner) tries to presign
    response = await second_auth_client.post(
        f"/api/v1/media/capsules/{capsule_id}/presign",
        json={
            "filename": "test.jpg",
            "content_type": "image/jpeg",
        },
    )

    assert response.status_code == 403
    data = response.json()
    assert data["detail"]["code"] == "NOT_OWNER"


# Test 4: POST /capsules/{id}/media/confirm creates MediaRef
@pytest.mark.asyncio
async def test_confirm_upload(auth_client: AsyncClient, test_capsule):
    """POST /capsules/{id}/media/confirm creates MediaRef."""
    capsule_id = test_capsule["id"]
    object_key = f"capsules/{capsule_id}/test-image.jpg"

    # Patch at the location where create_media_ref imports it
    with patch("app.services.media.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.stat_object = AsyncMock(
            return_value=MockObjectStat(size=1024, content_type="image/jpeg")
        )
        mock_minio_getter.return_value = mock_minio

        response = await auth_client.post(
            f"/api/v1/media/capsules/{capsule_id}/confirm",
            json={"object_key": object_key},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["capsule_id"] == capsule_id
        assert data["object_key"] == object_key
        assert data["content_type"] == "image/jpeg"
        assert data["size"] == 1024
        assert data["order"] == 0


# Test 5: POST /capsules/{id}/media/confirm returns 400 for non-existent object_key
@pytest.mark.asyncio
async def test_confirm_upload_file_not_uploaded(auth_client: AsyncClient, test_capsule):
    """POST /capsules/{id}/media/confirm returns 400 for non-existent object_key."""
    capsule_id = test_capsule["id"]

    # Patch at the location where create_media_ref imports it
    with patch("app.services.media.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.stat_object = AsyncMock(return_value=None)  # File not uploaded
        mock_minio_getter.return_value = mock_minio

        response = await auth_client.post(
            f"/api/v1/media/capsules/{capsule_id}/confirm",
            json={"object_key": "capsules/1/nonexistent.jpg"},
        )

        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "FILE_NOT_UPLOADED"


# Test 6: POST /capsules/{id}/media/confirm returns 400 for oversized file
@pytest.mark.asyncio
async def test_confirm_upload_file_too_large(auth_client: AsyncClient, test_capsule):
    """POST /capsules/{id}/media/confirm returns 400 for oversized file."""
    capsule_id = test_capsule["id"]

    # Patch at the location where create_media_ref imports it
    with patch("app.services.media.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.stat_object = AsyncMock(
            return_value=MockObjectStat(size=6 * 1024 * 1024, content_type="image/jpeg")  # 6MB > 5MB limit
        )
        mock_minio_getter.return_value = mock_minio

        response = await auth_client.post(
            f"/api/v1/media/capsules/{capsule_id}/confirm",
            json={"object_key": "capsules/1/large.jpg"},
        )

        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "FILE_TOO_LARGE"


# Test 7: POST /capsules/{id}/media/confirm returns 400 for invalid content type
@pytest.mark.asyncio
async def test_confirm_upload_invalid_content_type(auth_client: AsyncClient, test_capsule):
    """POST /capsules/{id}/media/confirm returns 400 for invalid content type."""
    capsule_id = test_capsule["id"]

    # Patch at the location where create_media_ref imports it
    with patch("app.services.media.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.stat_object = AsyncMock(
            return_value=MockObjectStat(size=1024, content_type="application/pdf")
        )
        mock_minio_getter.return_value = mock_minio

        response = await auth_client.post(
            f"/api/v1/media/capsules/{capsule_id}/confirm",
            json={"object_key": "capsules/1/doc.pdf"},
        )

        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "INVALID_CONTENT_TYPE"


# Placeholder tests from Wave 0 - will be updated in Task 3

@pytest.mark.asyncio
async def test_list_media():
    """GET /capsules/{id}/media returns list of media items."""
    pass  # TODO: implement in Task 3


@pytest.mark.asyncio
async def test_delete_media():
    """DELETE /media/{id} removes media from MinIO and database."""
    pass  # TODO: implement in Task 3


@pytest.mark.asyncio
async def test_avatar_upload():
    """POST /users/me/avatar/presign and confirm flow."""
    pass  # TODO: 04-03


@pytest.mark.asyncio
async def test_rate_limit():
    """Presign endpoint rate limited to 20/minute per user."""
    pass  # TODO: 04-04