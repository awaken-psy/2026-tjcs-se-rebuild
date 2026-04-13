"""Unit tests for media service layer."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.media_ref import MediaRef
from app.models.capsule import Capsule, Visibility
from app.services.media import (
    MAX_FILE_SIZE,
    ALLOWED_CONTENT_TYPES,
    create_media_ref,
    get_media_by_capsule,
    get_media_by_id,
    delete_media,
    reorder_media,
    get_next_order,
    verify_media_ownership,
)


class MockObjectStat:
    """Mock MinIO ObjectStat for testing."""
    def __init__(self, size: int, content_type: str):
        self.size = size
        self.content_type = content_type


@pytest.fixture
def mock_db():
    """Mock database session."""
    return AsyncMock(spec=AsyncSession)


@pytest.fixture
def mock_minio_stat():
    """Mock MinIO stat_object result."""
    return MockObjectStat(size=1024, content_type="image/jpeg")


@pytest.fixture
def mock_capsule():
    """Mock capsule instance."""
    capsule = MagicMock(spec=Capsule)
    capsule.id = 1
    capsule.creator_id = 10
    capsule.visibility = Visibility.private
    return capsule


@pytest.fixture
def mock_media_ref():
    """Mock MediaRef instance."""
    media = MagicMock(spec=MediaRef)
    media.id = 1
    media.capsule_id = 1
    media.object_key = "capsules/1/test.jpg"
    media.content_type = "image/jpeg"
    media.size = 1024
    media.order = 0
    return media


# Test 1: create_media_ref creates MediaRef after stat_object verification
@pytest.mark.asyncio
async def test_create_media_ref_success(mock_db, mock_capsule):
    """Test 1: create_media_ref creates MediaRef after stat_object verification."""
    with patch("app.services.media.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.stat_object = AsyncMock(return_value=MockObjectStat(size=1024, content_type="image/jpeg"))
        mock_minio_getter.return_value = mock_minio

        # Mock capsule query
        with patch("app.services.media.get_capsule_by_id", AsyncMock(return_value=mock_capsule)):
            result = await create_media_ref(mock_db, capsule_id=1, object_key="capsules/1/test.jpg", user_id=10)

            # Verify stat_object was called
            mock_minio.stat_object.assert_called_once_with("capsules/1/test.jpg")

            # Verify MediaRef was created
            mock_db.add.assert_called_once()
            mock_db.commit.assert_called_once()
            mock_db.refresh.assert_called_once()


# Test 2: create_media_ref raises ValueError if stat_object returns None
@pytest.mark.asyncio
async def test_create_media_ref_file_not_uploaded(mock_db, mock_capsule):
    """Test 2: create_media_ref raises ValueError if stat_object returns None."""
    with patch("app.services.media.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.stat_object = AsyncMock(return_value=None)  # File not uploaded
        mock_minio_getter.return_value = mock_minio

        with patch("app.services.media.get_capsule_by_id", AsyncMock(return_value=mock_capsule)):
            with pytest.raises(ValueError) as exc_info:
                await create_media_ref(mock_db, capsule_id=1, object_key="capsules/1/test.jpg", user_id=10)

            assert "File not found in storage" in str(exc_info.value)


# Test 3: create_media_ref raises ValueError if size > 5MB
@pytest.mark.asyncio
async def test_create_media_ref_file_too_large(mock_db, mock_capsule):
    """Test 3: create_media_ref raises ValueError if size > 5MB."""
    oversized_stat = MockObjectStat(size=MAX_FILE_SIZE + 1, content_type="image/jpeg")

    with patch("app.services.media.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.stat_object = AsyncMock(return_value=oversized_stat)
        mock_minio_getter.return_value = mock_minio

        with patch("app.services.media.get_capsule_by_id", AsyncMock(return_value=mock_capsule)):
            with pytest.raises(ValueError) as exc_info:
                await create_media_ref(mock_db, capsule_id=1, object_key="capsules/1/test.jpg", user_id=10)

            assert "File exceeds maximum size" in str(exc_info.value)


# Test 4: create_media_ref raises ValueError if content_type not in whitelist
@pytest.mark.asyncio
async def test_create_media_ref_invalid_content_type(mock_db, mock_capsule):
    """Test 4: create_media_ref raises ValueError if content_type not in whitelist."""
    invalid_stat = MockObjectStat(size=1024, content_type="application/pdf")

    with patch("app.services.media.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.stat_object = AsyncMock(return_value=invalid_stat)
        mock_minio_getter.return_value = mock_minio

        with patch("app.services.media.get_capsule_by_id", AsyncMock(return_value=mock_capsule)):
            with pytest.raises(ValueError) as exc_info:
                await create_media_ref(mock_db, capsule_id=1, object_key="capsules/1/test.pdf", user_id=10)

            assert "Invalid content type" in str(exc_info.value)


# Test 5: get_media_by_capsule returns ordered list
@pytest.mark.asyncio
async def test_get_media_by_capsule_ordered(mock_db):
    """Test 5: get_media_by_capsule returns ordered list."""
    # Mock query result
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [
        MagicMock(spec=MediaRef, order=0),
        MagicMock(spec=MediaRef, order=1),
        MagicMock(spec=MediaRef, order=2),
    ]
    mock_db.execute = AsyncMock(return_value=mock_result)

    result = await get_media_by_capsule(mock_db, capsule_id=1)

    assert len(result) == 3
    mock_db.execute.assert_called_once()


# Test 6: delete_media removes from MinIO and deletes MediaRef
@pytest.mark.asyncio
async def test_delete_media_removes_from_minio_and_db(mock_db, mock_media_ref):
    """Test 6: delete_media removes from MinIO and deletes MediaRef."""
    with patch("app.services.media.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.remove_object = AsyncMock(return_value=True)
        mock_minio_getter.return_value = mock_minio

        result = await delete_media(mock_db, mock_media_ref)

        # Verify MinIO removal
        mock_minio.remove_object.assert_called_once_with(mock_media_ref.object_key)

        # Verify DB deletion
        mock_db.delete.assert_called_once_with(mock_media_ref)
        mock_db.commit.assert_called_once()

        assert result == True


# Test 7: reorder_media updates order field for all items
@pytest.mark.asyncio
async def test_reorder_media_updates_order(mock_db):
    """Test 7: reorder_media updates order field for all items."""
    # Create mock media items
    media_1 = MagicMock(spec=MediaRef, id=3, capsule_id=1, order=0)
    media_2 = MagicMock(spec=MediaRef, id=1, capsule_id=1, order=1)
    media_3 = MagicMock(spec=MediaRef, id=2, capsule_id=1, order=2)

    # Mock get_media_by_id for each ID
    with patch("app.services.media.get_media_by_id", new_callable=AsyncMock) as mock_get_media:
        mock_get_media.side_effect = [media_1, media_2, media_3]

        # Reorder: [3, 1, 2] means id=3 should have order=0, id=1 should have order=1
        result = await reorder_media(mock_db, capsule_id=1, media_ids=[3, 1, 2])

        # Verify order updates
        assert media_1.order == 0  # First in list -> order 0
        assert media_2.order == 1  # Second in list -> order 1
        assert media_3.order == 2  # Third in list -> order 2

        mock_db.commit.assert_called_once()


# Additional tests for edge cases

@pytest.mark.asyncio
async def test_get_media_by_id_returns_none_if_not_found(mock_db):
    """Test get_media_by_id returns None if media not found."""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=mock_result)

    result = await get_media_by_id(mock_db, media_id=999)

    assert result is None


@pytest.mark.asyncio
async def test_get_next_order_returns_zero_for_empty_capsule(mock_db):
    """Test get_next_order returns 0 for capsule with no media."""
    mock_result = MagicMock()
    mock_result.scalar_one.return_value = 0
    mock_db.execute = AsyncMock(return_value=mock_result)

    result = await get_next_order(mock_db, capsule_id=1)

    assert result == 0


@pytest.mark.asyncio
async def test_verify_media_ownership_true(mock_db, mock_media_ref, mock_capsule):
    """Test verify_media_ownership returns True for owner."""
    with patch("app.services.media.get_capsule_by_id", AsyncMock(return_value=mock_capsule)):
        result = await verify_media_ownership(mock_media_ref, user_id=10, db=mock_db)

        assert result == True


@pytest.mark.asyncio
async def test_verify_media_ownership_false(mock_db, mock_media_ref, mock_capsule):
    """Test verify_media_ownership returns False for non-owner."""
    with patch("app.services.media.get_capsule_by_id", AsyncMock(return_value=mock_capsule)):
        result = await verify_media_ownership(mock_media_ref, user_id=99, db=mock_db)

        assert result == False


@pytest.mark.asyncio
async def test_create_media_ref_non_owner(mock_db):
    """Test create_media_ref raises ValueError if user is not capsule owner."""
    mock_capsule_non_owner = MagicMock(spec=Capsule)
    mock_capsule_non_owner.id = 1
    mock_capsule_non_owner.creator_id = 99  # Different user

    with patch("app.services.media.get_capsule_by_id", AsyncMock(return_value=mock_capsule_non_owner)):
        with pytest.raises(ValueError) as exc_info:
            await create_media_ref(mock_db, capsule_id=1, object_key="test.jpg", user_id=10)

        assert "Not authorized" in str(exc_info.value)


@pytest.mark.asyncio
async def test_create_media_ref_capsule_not_found(mock_db):
    """Test create_media_ref raises ValueError if capsule not found."""
    with patch("app.services.media.get_capsule_by_id", AsyncMock(return_value=None)):
        with pytest.raises(ValueError) as exc_info:
            await create_media_ref(mock_db, capsule_id=999, object_key="test.jpg", user_id=10)

        assert "Capsule not found" in str(exc_info.value)


@pytest.mark.asyncio
async def test_reorder_media_wrong_capsule(mock_db):
    """Test reorder_media raises ValueError if media belongs to different capsule."""
    media_wrong_capsule = MagicMock(spec=MediaRef, id=1, capsule_id=99, order=0)

    with patch("app.services.media.get_media_by_id", AsyncMock(return_value=media_wrong_capsule)):
        with pytest.raises(ValueError) as exc_info:
            await reorder_media(mock_db, capsule_id=1, media_ids=[1])

        assert "does not belong to capsule" in str(exc_info.value)


@pytest.mark.asyncio
async def test_reorder_media_not_found(mock_db):
    """Test reorder_media raises ValueError if media not found."""
    with patch("app.services.media.get_media_by_id", AsyncMock(return_value=None)):
        with pytest.raises(ValueError) as exc_info:
            await reorder_media(mock_db, capsule_id=1, media_ids=[999])

        assert "not found" in str(exc_info.value)