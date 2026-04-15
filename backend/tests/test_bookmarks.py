"""
Phase 5: Unlock & Push - Bookmark API Tests
Tests D-14, D-15 bookmark endpoints.
"""
import pytest
from httpx import AsyncClient
from sqlalchemy import text

from app.database import engine
from app.models.capsule import CapsuleStatus


@pytest.fixture
async def published_capsule(auth_client: AsyncClient) -> dict:
    """Create and publish a public capsule for bookmark tests."""
    response = await auth_client.post(
        "/api/v1/capsules",
        json={
            "title": "Bookmark Test Capsule",
            "content": "Secret bookmarked content",
            "latitude": 31.2844,
            "longitude": 121.2147,
            "visibility": "public",
            "unlock_type": "none",
        },
    )
    assert response.status_code == 201
    capsule_id = response.json()["id"]

    # Publish the capsule
    publish_resp = await auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")
    assert publish_resp.status_code == 200

    return {"id": capsule_id}


# --- D-14: Create bookmark (POST /bookmarks) ---


@pytest.mark.asyncio
async def test_create_bookmark(auth_client: AsyncClient, published_capsule: dict):
    """Bookmark a published capsule returns 201 with BookmarkResponse."""
    response = await auth_client.post(
        "/api/v1/bookmarks",
        json={"capsule_id": published_capsule["id"]},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["capsule_id"] == published_capsule["id"]
    assert "id" in data
    assert "created_at" in data


@pytest.mark.asyncio
async def test_create_bookmark_requires_auth(client: AsyncClient, published_capsule: dict):
    """Creating bookmark requires authentication."""
    response = await client.post(
        "/api/v1/bookmarks",
        json={"capsule_id": published_capsule["id"]},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_create_bookmark_already_bookmarked_returns_409(
    auth_client: AsyncClient, published_capsule: dict
):
    """Duplicate bookmark returns 409 Conflict."""
    # First bookmark
    await auth_client.post(
        "/api/v1/bookmarks",
        json={"capsule_id": published_capsule["id"]},
    )
    # Duplicate
    response = await auth_client.post(
        "/api/v1/bookmarks",
        json={"capsule_id": published_capsule["id"]},
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "ALREADY_BOOKMARKED"


@pytest.mark.asyncio
async def test_create_bookmark_capsule_not_found_returns_404(
    auth_client: AsyncClient,
):
    """Bookmarking non-existent capsule returns 404."""
    response = await auth_client.post(
        "/api/v1/bookmarks",
        json={"capsule_id": 99999},
    )
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "CAPSULE_NOT_FOUND"


@pytest.mark.asyncio
async def test_create_bookmark_draft_capsule_returns_404(
    auth_client: AsyncClient,
):
    """Bookmarking draft (not published) capsule returns 404."""
    # Create draft capsule
    create_resp = await auth_client.post(
        "/api/v1/capsules",
        json={
            "title": "Draft Capsule",
            "content": "Hidden",
            "latitude": 31.2844,
            "longitude": 121.2147,
            "visibility": "public",
            "unlock_type": "none",
        },
    )
    assert create_resp.status_code == 201
    capsule_id = create_resp.json()["id"]

    # Try to bookmark (not published) - should fail
    response = await auth_client.post(
        "/api/v1/bookmarks",
        json={"capsule_id": capsule_id},
    )
    assert response.status_code == 404


# --- D-15: Delete bookmark (DELETE /bookmarks/{capsule_id}) ---


@pytest.mark.asyncio
async def test_delete_bookmark(auth_client: AsyncClient, published_capsule: dict):
    """Removing bookmark returns 200."""
    # First bookmark
    await auth_client.post(
        "/api/v1/bookmarks",
        json={"capsule_id": published_capsule["id"]},
    )
    # Remove
    response = await auth_client.delete(f"/api/v1/bookmarks/{published_capsule['id']}")
    assert response.status_code == 200
    assert response.json()["detail"] == "Bookmark removed"


@pytest.mark.asyncio
async def test_delete_bookmark_requires_auth(client: AsyncClient, published_capsule: dict):
    """Deleting bookmark requires authentication."""
    response = await client.delete(f"/api/v1/bookmarks/{published_capsule['id']}")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_delete_bookmark_not_found_returns_404(
    auth_client: AsyncClient,
):
    """Removing non-existent bookmark returns 404."""
    response = await auth_client.delete("/api/v1/bookmarks/99999")
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "BOOKMARK_NOT_FOUND"


# --- GET /bookmarks (list user's bookmarks) ---


@pytest.mark.asyncio
async def test_list_bookmarks(
    auth_client: AsyncClient, published_capsule: dict
):
    """List bookmarks returns paginated results."""
    # Bookmark the capsule
    await auth_client.post(
        "/api/v1/bookmarks",
        json={"capsule_id": published_capsule["id"]},
    )
    # List
    response = await auth_client.get("/api/v1/bookmarks")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert "page" in data
    assert "page_size" in data
    assert len(data["items"]) == 1
    assert data["items"][0]["capsule_id"] == published_capsule["id"]


@pytest.mark.asyncio
async def test_list_bookmarks_requires_auth(client: AsyncClient):
    """Listing bookmarks requires authentication."""
    response = await client.get("/api/v1/bookmarks")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_bookmarks_pagination(
    auth_client: AsyncClient,
):
    """List bookmarks supports pagination."""
    response = await auth_client.get("/api/v1/bookmarks?page=1&page_size=10")
    assert response.status_code == 200
    data = response.json()
    assert data["page"] == 1
    assert data["page_size"] == 10


# --- GET /bookmarks/check/{capsule_id} ---


@pytest.mark.asyncio
async def test_check_bookmark_true(
    auth_client: AsyncClient, published_capsule: dict
):
    """Check bookmark returns true for bookmarked capsule."""
    # Bookmark first
    await auth_client.post(
        "/api/v1/bookmarks",
        json={"capsule_id": published_capsule["id"]},
    )
    # Check
    response = await auth_client.get(f"/api/v1/bookmarks/check/{published_capsule['id']}")
    assert response.status_code == 200
    assert response.json()["bookmarked"] is True


@pytest.mark.asyncio
async def test_check_bookmark_false(
    auth_client: AsyncClient, published_capsule: dict
):
    """Check bookmark returns false for non-bookmarked capsule."""
    response = await auth_client.get(f"/api/v1/bookmarks/check/{published_capsule['id']}")
    assert response.status_code == 200
    assert response.json()["bookmarked"] is False


@pytest.mark.asyncio
async def test_check_bookmark_requires_auth(client: AsyncClient, published_capsule: dict):
    """Checking bookmark requires authentication."""
    response = await client.get(f"/api/v1/bookmarks/check/{published_capsule['id']}")
    assert response.status_code == 401


# --- UNLK-03: Public unlocked capsule content visibility ---

@pytest.mark.asyncio
async def test_unlocked_public_capsule_non_owner_sees_content(
    auth_client: AsyncClient, second_auth_client: AsyncClient
):
    """Non-owner can view full content of unlocked public capsule. Per UNLK-03."""
    # Create capsule with owner
    create_resp = await auth_client.post(
        "/api/v1/capsules",
        json={
            "title": "Public Capsule",
            "content": "This is the full secret content",
            "latitude": 31.2844,
            "longitude": 121.2147,
            "visibility": "public",
            "unlock_type": "none",
        },
    )
    assert create_resp.status_code == 201
    capsule_id = create_resp.json()["id"]

    # Publish
    await auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")

    # Set status to unlocked directly (simulating unlock via Phase 5 logic)
    async with engine.begin() as conn:
        await conn.execute(
            text("UPDATE capsules SET status = :status WHERE id = :id"),
            {"status": CapsuleStatus.unlocked.value, "id": capsule_id},
        )

    # Non-owner accesses the unlocked public capsule
    get_resp = await second_auth_client.get(f"/api/v1/capsules/{capsule_id}")
    assert get_resp.status_code == 200
    data = get_resp.json()
    assert data["content"] == "This is the full secret content"
    assert data["status"] == "unlocked"
