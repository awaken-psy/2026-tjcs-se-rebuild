"""Integration tests for media API endpoints."""
import pytest
from httpx import ASGITransport, AsyncClient
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime, timedelta, timezone

from app.database import engine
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
            "latitude": 31.2844,
            "longitude": 121.2147,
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


# Task 3 tests: list, delete, get-url, reorder

# Test 8: GET /capsules/{id}/media returns media list
@pytest.mark.asyncio
async def test_list_media(auth_client: AsyncClient, test_capsule):
    """GET /capsules/{id}/media returns list of media items."""
    capsule_id = test_capsule["id"]

    # First, create a media item
    with patch("app.services.media.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.stat_object = AsyncMock(
            return_value=MockObjectStat(size=1024, content_type="image/jpeg")
        )
        mock_minio_getter.return_value = mock_minio

        await auth_client.post(
            f"/api/v1/media/capsules/{capsule_id}/confirm",
            json={"object_key": f"capsules/{capsule_id}/test1.jpg"},
        )

    # Now list media
    response = await auth_client.get(f"/api/v1/media/capsules/{capsule_id}")

    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] == 1
    assert len(data["items"]) == 1


# Test 9: DELETE /media/{id} removes from MinIO and database
@pytest.mark.asyncio
async def test_delete_media(auth_client: AsyncClient, test_capsule):
    """DELETE /media/{id} removes media from MinIO and database."""
    capsule_id = test_capsule["id"]

    # Create a media item first
    with patch("app.services.media.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.stat_object = AsyncMock(
            return_value=MockObjectStat(size=1024, content_type="image/jpeg")
        )
        mock_minio_getter.return_value = mock_minio

        create_response = await auth_client.post(
            f"/api/v1/media/capsules/{capsule_id}/confirm",
            json={"object_key": f"capsules/{capsule_id}/test-delete.jpg"},
        )
        media_id = create_response.json()["id"]

    # Delete the media
    with patch("app.api.v1.media.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.remove_object = AsyncMock(return_value=True)
        mock_minio_getter.return_value = mock_minio

        response = await auth_client.delete(f"/api/v1/media/{media_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["code"] == "MEDIA_DELETED"


# Test 10: DELETE /media/{id} returns 403 for non-owner
@pytest.mark.asyncio
async def test_delete_media_non_owner(auth_client: AsyncClient, test_capsule, second_auth_client: AsyncClient):
    """DELETE /media/{id} returns 403 for non-owner."""
    capsule_id = test_capsule["id"]

    # Create a media item as first user
    with patch("app.services.media.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.stat_object = AsyncMock(
            return_value=MockObjectStat(size=1024, content_type="image/jpeg")
        )
        mock_minio_getter.return_value = mock_minio

        create_response = await auth_client.post(
            f"/api/v1/media/capsules/{capsule_id}/confirm",
            json={"object_key": f"capsules/{capsule_id}/test-owner.jpg"},
        )
        media_id = create_response.json()["id"]

    # Second user tries to delete
    response = await second_auth_client.delete(f"/api/v1/media/{media_id}")

    assert response.status_code == 403
    data = response.json()
    assert data["detail"]["code"] == "NOT_OWNER"


# Test 11: GET /media/{id}/url returns presigned GET URL
@pytest.mark.asyncio
async def test_get_media_url(auth_client: AsyncClient, test_capsule):
    """GET /media/{id}/url returns presigned GET URL."""
    capsule_id = test_capsule["id"]

    # Create a media item first
    with patch("app.services.media.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.stat_object = AsyncMock(
            return_value=MockObjectStat(size=1024, content_type="image/jpeg")
        )
        mock_minio_getter.return_value = mock_minio

        create_response = await auth_client.post(
            f"/api/v1/media/capsules/{capsule_id}/confirm",
            json={"object_key": f"capsules/{capsule_id}/test-url.jpg"},
        )
        media_id = create_response.json()["id"]

    # Get presigned URL
    with patch("app.api.v1.media.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.presigned_get_url = AsyncMock(
            return_value="https://minio.example.com/presigned-get-url"
        )
        mock_minio_getter.return_value = mock_minio

        response = await auth_client.get(f"/api/v1/media/{media_id}/url")

        assert response.status_code == 200
        data = response.json()
        assert "url" in data
        assert "expires_at" in data
        assert data["url"] == "https://minio.example.com/presigned-get-url"


# Test 12: POST /media/reorder updates order fields
@pytest.mark.asyncio
async def test_reorder_media(auth_client: AsyncClient, test_capsule):
    """POST /media/reorder updates order fields."""
    capsule_id = test_capsule["id"]

    # Create 3 media items
    media_ids = []
    with patch("app.services.media.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.stat_object = AsyncMock(
            return_value=MockObjectStat(size=1024, content_type="image/jpeg")
        )
        mock_minio_getter.return_value = mock_minio

        for i in range(3):
            response = await auth_client.post(
                f"/api/v1/media/capsules/{capsule_id}/confirm",
                json={"object_key": f"capsules/{capsule_id}/test-reorder-{i}.jpg"},
            )
            media_ids.append(response.json()["id"])

    # Reorder: [id2, id0, id1]
    response = await auth_client.post(
        "/api/v1/media/reorder",
        json={
            "media_ids": [media_ids[2], media_ids[0], media_ids[1]],
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 3
    # Verify new order
    assert data["items"][0]["id"] == media_ids[2]
    assert data["items"][0]["order"] == 0
    assert data["items"][1]["id"] == media_ids[0]
    assert data["items"][1]["order"] == 1
    assert data["items"][2]["id"] == media_ids[1]
    assert data["items"][2]["order"] == 2


# Test 13: POST /media/reorder returns 403 if media not owned by user
@pytest.mark.asyncio
async def test_reorder_media_not_owned(auth_client: AsyncClient, test_capsule, second_auth_client: AsyncClient):
    """POST /media/reorder returns 403 if media not owned by user."""
    capsule_id = test_capsule["id"]

    # Create media as first user
    media_id = None
    with patch("app.services.media.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.stat_object = AsyncMock(
            return_value=MockObjectStat(size=1024, content_type="image/jpeg")
        )
        mock_minio_getter.return_value = mock_minio

        response = await auth_client.post(
            f"/api/v1/media/capsules/{capsule_id}/confirm",
            json={"object_key": f"capsules/{capsule_id}/test-reorder-owner.jpg"},
        )
        media_id = response.json()["id"]

    # Second user tries to reorder
    response = await second_auth_client.post(
        "/api/v1/media/reorder",
        json={"media_ids": [media_id]},
    )

    assert response.status_code == 403
    data = response.json()
    assert data["detail"]["code"] == "NOT_OWNER"


# Avatar upload tests (Plan 04-03)


@pytest.mark.asyncio
async def test_avatar_presign_endpoint(auth_client: AsyncClient):
    """POST /users/me/avatar/presign returns presigned URL with avatars/{user_id}/ prefix."""
    with patch("app.api.v1.avatars.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.presigned_put_url = AsyncMock(
            return_value="https://minio.example.com/avatar-presigned-url"
        )
        mock_minio_getter.return_value = mock_minio

        response = await auth_client.post(
            "/api/v1/users/me/avatar/presign",
            json={
                "filename": "avatar.jpg",
                "content_type": "image/jpeg",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert "upload_url" in data
        assert "object_key" in data
        assert "expires_at" in data
        # Per D-14: avatar path prefix is avatars/{user_id}/
        assert "avatars/" in data["object_key"]


@pytest.mark.asyncio
async def test_avatar_confirm_endpoint(auth_client: AsyncClient):
    """POST /users/me/avatar/confirm updates User.avatar_url."""
    object_key = "avatars/1/test-avatar.jpg"

    with patch("app.api.v1.avatars.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.stat_object = AsyncMock(
            return_value=MockObjectStat(size=1024, content_type="image/jpeg")
        )
        mock_minio.remove_object = AsyncMock(return_value=True)
        mock_minio_getter.return_value = mock_minio

        response = await auth_client.post(
            "/api/v1/users/me/avatar/confirm",
            json={"object_key": object_key},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["avatar_url"] == object_key


@pytest.mark.asyncio
async def test_avatar_confirm_replaces_old_avatar(auth_client: AsyncClient):
    """Old avatar is deleted when a new one is uploaded."""
    # First upload: set avatar_url
    first_key = "avatars/1/first-avatar.jpg"
    with patch("app.api.v1.avatars.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.stat_object = AsyncMock(
            return_value=MockObjectStat(size=1024, content_type="image/jpeg")
        )
        mock_minio.remove_object = AsyncMock(return_value=True)
        mock_minio_getter.return_value = mock_minio

        response = await auth_client.post(
            "/api/v1/users/me/avatar/confirm",
            json={"object_key": first_key},
        )
        assert response.status_code == 200
        assert response.json()["avatar_url"] == first_key

    # Second upload: should delete old avatar
    second_key = "avatars/1/second-avatar.jpg"
    with patch("app.api.v1.avatars.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.stat_object = AsyncMock(
            return_value=MockObjectStat(size=2048, content_type="image/png")
        )
        mock_minio.remove_object = AsyncMock(return_value=True)
        mock_minio_getter.return_value = mock_minio

        response = await auth_client.post(
            "/api/v1/users/me/avatar/confirm",
            json={"object_key": second_key},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["avatar_url"] == second_key
        # Old avatar should have been deleted
        mock_minio.remove_object.assert_called_once_with(first_key)


@pytest.mark.asyncio
async def test_avatar_confirm_file_not_uploaded(auth_client: AsyncClient):
    """POST /users/me/avatar/confirm returns 400 for non-existent file."""
    with patch("app.api.v1.avatars.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.stat_object = AsyncMock(return_value=None)  # File not uploaded
        mock_minio_getter.return_value = mock_minio

        response = await auth_client.post(
            "/api/v1/users/me/avatar/confirm",
            json={"object_key": "avatars/1/nonexistent.jpg"},
        )

        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "AVATAR_VALIDATION_FAILED"


@pytest.mark.asyncio
async def test_avatar_confirm_file_too_large(auth_client: AsyncClient):
    """POST /users/me/avatar/confirm returns 400 for oversized file."""
    with patch("app.api.v1.avatars.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.stat_object = AsyncMock(
            return_value=MockObjectStat(size=6 * 1024 * 1024, content_type="image/jpeg")
        )
        mock_minio_getter.return_value = mock_minio

        response = await auth_client.post(
            "/api/v1/users/me/avatar/confirm",
            json={"object_key": "avatars/1/large.jpg"},
        )

        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "AVATAR_VALIDATION_FAILED"


@pytest.mark.asyncio
async def test_avatar_presign_unauthorized(client: AsyncClient):
    """POST /users/me/avatar/presign requires authentication."""
    response = await client.post(
        "/api/v1/users/me/avatar/presign",
        json={"filename": "avatar.jpg", "content_type": "image/jpeg"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_rate_limit():
    """Presign endpoint rate limited to 20/minute per user."""
    pass  # TODO: 04-04


# Friends-only media access tests (Phase 9 - Task 2)


@pytest.mark.asyncio
async def test_get_media_url_friends_only_as_friend(
    auth_client: AsyncClient,
    second_auth_client: AsyncClient,
    friends_only_capsule_with_media: tuple[int, int, int]
):
    """Test that friends can get presigned URL for friends-only capsule media."""
    capsule_id, media_id, friend_id = friends_only_capsule_with_media

    with patch("app.api.v1.media.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.presigned_get_url = AsyncMock(
            return_value="https://minio.example.com/presigned-get-url"
        )
        mock_minio_getter.return_value = mock_minio

        # Friend should be able to get the media URL
        resp = await second_auth_client.get(f"/api/v1/media/{media_id}/url")
        assert resp.status_code == 200
        data = resp.json()
        assert "url" in data
        assert data["url"].startswith("http")


@pytest.mark.asyncio
async def test_get_media_url_friends_only_as_non_friend_returns_403(
    auth_client: AsyncClient,
    db_session: AsyncSession,
    friends_only_capsule_with_media: tuple[int, int, int]
):
    """Test that non-friends cannot get presigned URL for friends-only capsule media."""
    capsule_id, media_id, friend_id = friends_only_capsule_with_media

    # Create a third user who is NOT a friend
    from app.models.user import User
    from sqlalchemy.ext.asyncio import AsyncSession as AS
    from app.core.security import create_access_token
    from app.main import app

    async with AS(engine) as db:
        third_user = User(
            email="third@example.com",
            phone="13800138003",
            hashed_password="hash",
            display_name="Third User"
        )
        db.add(third_user)
        await db.commit()
        await db.refresh(third_user)

        # Login as third user
        token = create_access_token(third_user.id)
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as third_client:
            third_client.headers["Authorization"] = f"Bearer {token}"

            # Non-friend should get 403
            resp = await third_client.get(f"/api/v1/media/{media_id}/url")
            assert resp.status_code == 403
            assert resp.json()["detail"]["code"] == "NOT_FRIEND"


@pytest.mark.asyncio
async def test_get_media_url_pending_friendship_returns_403(
    auth_client: AsyncClient,
    second_auth_client: AsyncClient,
    pending_friendship_capsule_with_media: tuple[int, int, int]
):
    """Test that pending friendship does not grant access to friends-only capsule media."""
    capsule_id, media_id, friend_id = pending_friendship_capsule_with_media

    with patch("app.api.v1.media.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.presigned_get_url = AsyncMock(
            return_value="https://minio.example.com/presigned-get-url"
        )
        mock_minio_getter.return_value = mock_minio

        # User with pending friendship should get 403
        resp = await second_auth_client.get(f"/api/v1/media/{media_id}/url")
        assert resp.status_code == 403
        assert resp.json()["detail"]["code"] == "NOT_FRIEND"


@pytest.mark.asyncio
async def test_list_media_friends_only_as_friend(
    auth_client: AsyncClient,
    second_auth_client: AsyncClient,
    friends_only_capsule_with_media: tuple[int, int, int]
):
    """Test that friends can list media for friends-only capsules."""
    capsule_id, media_id, friend_id = friends_only_capsule_with_media

    # Friend should be able to list media
    resp = await second_auth_client.get(f"/api/v1/media/capsules/{capsule_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert "items" in data
    assert len(data["items"]) == 1
    assert data["items"][0]["id"] == media_id


@pytest.mark.asyncio
async def test_list_media_friends_only_as_non_friend_returns_403(
    auth_client: AsyncClient,
    db_session: AsyncSession,
    friends_only_capsule_with_media: tuple[int, int, int]
):
    """Test that non-friends cannot list media for friends-only capsules."""
    capsule_id, media_id, friend_id = friends_only_capsule_with_media

    # Create a third user who is NOT a friend
    from app.models.user import User
    from sqlalchemy.ext.asyncio import AsyncSession as AS
    from app.core.security import create_access_token
    from app.main import app

    async with AS(engine) as db:
        third_user = User(
            email="third@example.com",
            phone="13800138003",
            hashed_password="hash",
            display_name="Third User"
        )
        db.add(third_user)
        await db.commit()
        await db.refresh(third_user)

        # Login as third user
        token = create_access_token(third_user.id)
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as third_client:
            third_client.headers["Authorization"] = f"Bearer {token}"

            # Non-friend should get 403
            resp = await third_client.get(f"/api/v1/media/capsules/{capsule_id}")
            assert resp.status_code == 403
            assert resp.json()["detail"]["code"] == "NOT_FRIEND"