"""Unit tests for MinIO service with mocked client."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import timedelta

from minio.error import S3Error


# Test fixtures for mocked MinIO client
@pytest.fixture
def mock_minio_client():
    """Create a mocked MinIO client."""
    client = MagicMock()
    client.presigned_put_object.return_value = "http://minio/bucket/key?signature=abc"
    client.presigned_get_object.return_value = "http://minio/bucket/key?signature=xyz"
    client.bucket_exists.return_value = True
    return client


@pytest.fixture
def mock_minio_service(mock_minio_client):
    """Create MinioService with mocked client."""
    with patch("app.services.minio.Minio", return_value=mock_minio_client):
        from app.services.minio import MinioService
        service = MinioService()
        return service


# --- Test 1: presigned_put_url returns URL containing bucket name and object key ---
@pytest.mark.asyncio
async def test_presigned_put_url_returns_url(mock_minio_service, mock_minio_client):
    """presigned_put_url returns URL containing bucket name and object key."""
    url = await mock_minio_service.presigned_put_url("test/object.jpg")

    assert "signature=abc" in url
    mock_minio_client.presigned_put_object.assert_called_once()
    # call_args: (bucket_name, object_name, expires)
    call_args = mock_minio_client.presigned_put_object.call_args[0]
    assert call_args[1] == "test/object.jpg"  # object_name is second positional arg


# --- Test 2: presigned_get_url returns URL with signature query param ---
@pytest.mark.asyncio
async def test_presigned_get_url_returns_url(mock_minio_service, mock_minio_client):
    """presigned_get_url returns URL with signature query param."""
    url = await mock_minio_service.presigned_get_url("test/object.jpg")

    assert "signature=xyz" in url
    mock_minio_client.presigned_get_object.assert_called_once()


# --- Test 3: stat_object returns file metadata when file exists ---
@pytest.mark.asyncio
async def test_stat_object_returns_metadata(mock_minio_service, mock_minio_client):
    """stat_object returns file metadata (size, content_type) when file exists."""
    mock_stat = MagicMock()
    mock_stat.size = 1024
    mock_stat.content_type = "image/jpeg"
    mock_minio_client.stat_object.return_value = mock_stat

    result = await mock_minio_service.stat_object("test/object.jpg")

    assert result is not None
    assert result.size == 1024
    assert result.content_type == "image/jpeg"


# --- Test 3b: stat_object returns None when file not found ---
@pytest.mark.asyncio
async def test_stat_object_returns_none_when_not_found(mock_minio_service, mock_minio_client):
    """stat_object returns None when file not found (NoSuchKey)."""
    mock_response = MagicMock()
    mock_minio_client.stat_object.side_effect = S3Error(
        mock_response,  # response
        "NoSuchKey",
        "Object not found",
        resource="test/object.jpg",
        request_id="req123",
        host_id="host456",
    )

    result = await mock_minio_service.stat_object("test/object.jpg")

    assert result is None


# --- Test 4: remove_object successfully deletes mocked object ---
@pytest.mark.asyncio
async def test_remove_object_deletes_file(mock_minio_service, mock_minio_client):
    """remove_object successfully deletes mocked object."""
    result = await mock_minio_service.remove_object("test/object.jpg")

    assert result is True
    mock_minio_client.remove_object.assert_called_once_with(
        "timecapsule", "test/object.jpg"
    )


# --- Test 4b: remove_object returns False on failure ---
@pytest.mark.asyncio
async def test_remove_object_returns_false_on_failure(mock_minio_service, mock_minio_client):
    """remove_object returns False on S3Error."""
    mock_response = MagicMock()
    mock_minio_client.remove_object.side_effect = S3Error(
        mock_response,  # response
        "InternalError",
        "Internal error",
        resource="test/object.jpg",
        request_id="req123",
        host_id="host456",
    )

    result = await mock_minio_service.remove_object("test/object.jpg")

    assert result is False


# --- Test 5: remove_objects_by_prefix deletes multiple mocked objects ---
@pytest.mark.asyncio
async def test_remove_objects_by_prefix_deletes_all(mock_minio_service, mock_minio_client):
    """remove_objects_by_prefix deletes multiple mocked objects."""
    mock_objects = [
        MagicMock(object_name="capsules/123/uuid1.jpg"),
        MagicMock(object_name="capsules/123/uuid2.jpg"),
        MagicMock(object_name="capsules/123/uuid3.jpg"),
    ]
    mock_minio_client.list_objects.return_value = iter(mock_objects)

    result = await mock_minio_service.remove_objects_by_prefix("capsules/123/")

    assert result == 3
    assert mock_minio_client.remove_object.call_count == 3


# --- Test 5b: remove_objects_by_prefix returns 0 when no objects ---
@pytest.mark.asyncio
async def test_remove_objects_by_prefix_returns_zero_when_empty(mock_minio_service, mock_minio_client):
    """remove_objects_by_prefix returns 0 when no objects match prefix."""
    mock_minio_client.list_objects.return_value = iter([])

    result = await mock_minio_service.remove_objects_by_prefix("capsules/999/")

    assert result == 0


# --- Test 6: ensure_bucket_exists creates bucket if missing ---
@pytest.mark.asyncio
async def test_ensure_bucket_exists_creates_bucket(mock_minio_client):
    """ensure_bucket_exists creates bucket if missing."""
    mock_minio_client.bucket_exists.return_value = False

    with patch("app.services.minio.Minio", return_value=mock_minio_client):
        from app.services.minio import MinioService
        service = MinioService()
        service.ensure_bucket_exists()

    mock_minio_client.make_bucket.assert_called_once_with("timecapsule")


# --- Test 6b: ensure_bucket_exists does nothing if bucket exists ---
@pytest.mark.asyncio
async def test_ensure_bucket_exists_skips_if_exists(mock_minio_client):
    """ensure_bucket_exists does nothing if bucket already exists."""
    mock_minio_client.bucket_exists.return_value = True

    with patch("app.services.minio.Minio", return_value=mock_minio_client):
        from app.services.minio import MinioService
        service = MinioService()
        service.ensure_bucket_exists()

    mock_minio_client.make_bucket.assert_not_called()


# --- Test 7: generate_object_key creates safe UUID-based keys ---
def test_generate_object_key_uses_uuid():
    """generate_object_key creates UUID-based keys for security."""
    from app.services.minio import generate_object_key

    key = generate_object_key("capsules/42", "jpg")

    # Key should start with the prefix
    assert key.startswith("capsules/42/")
    assert ".jpg" in key
    # Should NOT contain original filename
    assert "myphoto" not in key


def test_generate_object_key_prevents_path_traversal():
    """generate_object_key prevents path traversal attacks."""
    from app.services.minio import generate_object_key

    # Even if someone tries to inject paths, UUID ensures safety
    key = generate_object_key("../../../etc/passwd", "jpg")

    # Should NOT contain ../ path traversal components
    assert ".." not in key
    # UUID ensures uniqueness regardless of prefix content
    assert key.count("/") >= 1  # at least prefix/uuid.ext
