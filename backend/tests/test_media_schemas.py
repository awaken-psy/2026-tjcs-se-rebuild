"""Unit tests for media Pydantic schemas."""
import pytest
from pydantic import ValidationError


# --- Test 1: PresignRequest validates filename and content_type ---
def test_presign_request_valid():
    """PresignRequest validates filename and content_type."""
    from app.schemas.media import PresignRequest

    req = PresignRequest(filename="photo.jpg", content_type="image/jpeg")
    assert req.filename == "photo.jpg"
    assert req.content_type == "image/jpeg"


# --- Test 2: PresignRequest rejects unsupported content_type ---
def test_presign_request_rejects_invalid_content_type():
    """PresignRequest rejects unsupported content_type (not jpeg/png)."""
    from app.schemas.media import PresignRequest

    with pytest.raises(ValidationError) as exc_info:
        PresignRequest(filename="doc.pdf", content_type="application/pdf")

    errors = exc_info.value.errors()
    assert any(e["loc"] == ("content_type",) for e in errors)


def test_presign_request_accepts_png():
    """PresignRequest accepts image/png."""
    from app.schemas.media import PresignRequest

    req = PresignRequest(filename="photo.png", content_type="image/png")
    assert req.content_type == "image/png"


# --- Test 3: PresignRequest rejects path traversal in filename ---
def test_presign_request_rejects_path_traversal():
    """PresignRequest rejects path separators in filename (security)."""
    from app.schemas.media import PresignRequest

    with pytest.raises(ValidationError) as exc_info:
        PresignRequest(filename="../../../etc/passwd", content_type="image/jpeg")

    errors = exc_info.value.errors()
    assert any(e["loc"] == ("filename",) for e in errors)


def test_presign_request_rejects_backslash():
    """PresignRequest rejects backslash in filename."""
    from app.schemas.media import PresignRequest

    with pytest.raises(ValidationError) as exc_info:
        PresignRequest(filename="folder\\file.jpg", content_type="image/jpeg")

    errors = exc_info.value.errors()
    assert any(e["loc"] == ("filename",) for e in errors)


def test_presign_request_rejects_double_dot():
    """PresignRequest rejects .. in filename."""
    from app.schemas.media import PresignRequest

    with pytest.raises(ValidationError) as exc_info:
        PresignRequest(filename="..secret.jpg", content_type="image/jpeg")

    errors = exc_info.value.errors()
    assert any(e["loc"] == ("filename",) for e in errors)


# --- Test 4: PresignResponse contains required fields ---
def test_presign_response_fields():
    """PresignResponse contains upload_url, object_key, expires_at."""
    from datetime import datetime, timezone
    from app.schemas.media import PresignResponse

    expires = datetime.now(timezone.utc)
    resp = PresignResponse(
        upload_url="http://minio/bucket/key?sig=abc",
        object_key="capsules/1/uuid.jpg",
        expires_at=expires,
    )
    assert resp.upload_url == "http://minio/bucket/key?sig=abc"
    assert resp.object_key == "capsules/1/uuid.jpg"
    assert resp.expires_at == expires


# --- Test 5: ConfirmUploadRequest validates object_key ---
def test_confirm_upload_request_valid():
    """ConfirmUploadRequest validates object_key."""
    from app.schemas.media import ConfirmUploadRequest

    req = ConfirmUploadRequest(object_key="capsules/1/uuid.jpg")
    assert req.object_key == "capsules/1/uuid.jpg"


# --- Test 6: MediaResponse serializes correctly ---
def test_media_response_from_attributes():
    """MediaResponse serializes MediaRef model correctly."""
    from datetime import datetime, timezone
    from app.schemas.media import MediaResponse

    # Simulate a MediaRef-like object
    class MockMediaRef:
        id = 1
        capsule_id = 42
        object_key = "capsules/42/uuid.jpg"
        content_type = "image/jpeg"
        size = 1024
        order = 0
        created_at = datetime.now(timezone.utc)

    resp = MediaResponse.model_validate(MockMediaRef())
    assert resp.id == 1
    assert resp.capsule_id == 42
    assert resp.object_key == "capsules/42/uuid.jpg"


# --- Test 7: MediaListResponse ---
def test_media_list_response():
    """MediaListResponse contains items and total."""
    from datetime import datetime, timezone
    from app.schemas.media import MediaListResponse, MediaResponse

    resp = MediaListResponse(items=[], total=0)
    assert resp.items == []
    assert resp.total == 0


# --- Test 8: ReorderRequest validates non-empty list ---
def test_reorder_request_validates_non_empty():
    """ReorderRequest validates media_ids is non-empty."""
    from app.schemas.media import ReorderRequest

    # Valid case
    req = ReorderRequest(media_ids=[3, 1, 2])
    assert req.media_ids == [3, 1, 2]

    # Invalid: empty list
    with pytest.raises(ValidationError) as exc_info:
        ReorderRequest(media_ids=[])

    errors = exc_info.value.errors()
    assert any(e["loc"] == ("media_ids",) for e in errors)


# --- Test 9: AvatarPresignRequest ---
def test_avatar_presign_request_valid():
    """AvatarPresignRequest validates filename and content_type."""
    from app.schemas.media import AvatarPresignRequest

    req = AvatarPresignRequest(filename="avatar.jpg", content_type="image/jpeg")
    assert req.filename == "avatar.jpg"


def test_avatar_presign_request_rejects_invalid_type():
    """AvatarPresignRequest rejects non-image content_type."""
    from app.schemas.media import AvatarPresignRequest

    with pytest.raises(ValidationError):
        AvatarPresignRequest(filename="doc.pdf", content_type="application/pdf")


# --- Test 10: AvatarConfirmRequest ---
def test_avatar_confirm_request_valid():
    """AvatarConfirmRequest validates object_key."""
    from app.schemas.media import AvatarConfirmRequest

    req = AvatarConfirmRequest(object_key="avatars/1/uuid.jpg")
    assert req.object_key == "avatars/1/uuid.jpg"
