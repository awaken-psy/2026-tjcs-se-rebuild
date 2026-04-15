"""
Phase 7: Social & Friends - Comment API Tests
Tests SOCL-02 comment endpoints.
"""
import pytest
from httpx import AsyncClient
from sqlalchemy import text

from app.database import engine
from app.models.capsule import CapsuleStatus


@pytest.fixture
async def published_capsule_for_comments(auth_client: AsyncClient) -> dict:
    """Create and publish a public capsule for comment tests."""
    response = await auth_client.post(
        "/api/v1/capsules",
        json={
            "title": "Comment Test Capsule",
            "content": "Content for commenting",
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


@pytest.fixture
async def unlocked_capsule_for_comments(auth_client: AsyncClient) -> dict:
    """Create an unlocked public capsule for comment tests."""
    response = await auth_client.post(
        "/api/v1/capsules",
        json={
            "title": "Unlocked Comment Capsule",
            "content": "Unlocked content for commenting",
            "latitude": 31.2944,
            "longitude": 121.2247,
            "visibility": "public",
            "unlock_type": "none",
        },
    )
    assert response.status_code == 201
    capsule_id = response.json()["id"]

    # Publish and unlock
    await auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")

    # Set status to unlocked
    async with engine.begin() as conn:
        await conn.execute(
            text("UPDATE capsules SET status = :status WHERE id = :id"),
            {"status": CapsuleStatus.unlocked.value, "id": capsule_id},
        )

    return {"id": capsule_id}


# --- SOCL-02: Create comment (POST /comments) ---


@pytest.mark.asyncio
async def test_create_comment_on_public_capsule(
    auth_client: AsyncClient, published_capsule_for_comments: dict
):
    """Comment on a public capsule returns 201 with comment data."""
    response = await auth_client.post(
        "/api/v1/comments",
        json={
            "capsule_id": published_capsule_for_comments["id"],
            "content": "Great capsule!",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["capsule_id"] == published_capsule_for_comments["id"]
    assert data["content"] == "Great capsule!"
    assert data["parent_id"] is None
    assert "id" in data
    assert "created_at" in data
    assert "user_display_name" in data


@pytest.mark.asyncio
async def test_create_nested_reply(
    auth_client: AsyncClient, published_capsule_for_comments: dict
):
    """Create a nested reply with parent_id."""
    # First create a root comment
    root_resp = await auth_client.post(
        "/api/v1/comments",
        json={
            "capsule_id": published_capsule_for_comments["id"],
            "content": "Root comment",
        },
    )
    assert root_resp.status_code == 201
    root_id = root_resp.json()["id"]

    # Create a reply
    reply_resp = await auth_client.post(
        "/api/v1/comments",
        json={
            "capsule_id": published_capsule_for_comments["id"],
            "content": "This is a reply",
            "parent_id": root_id,
        },
    )
    assert reply_resp.status_code == 201
    data = reply_resp.json()
    assert data["parent_id"] == root_id
    assert data["content"] == "This is a reply"


@pytest.mark.asyncio
async def test_create_comment_on_draft_returns_404(auth_client: AsyncClient):
    """Commenting on a draft capsule returns 404."""
    # Create draft capsule (not published)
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

    # Try to comment on draft - should fail
    response = await auth_client.post(
        "/api/v1/comments",
        json={"capsule_id": capsule_id, "content": "Test"},
    )
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "CAPSULE_NOT_FOUND"


@pytest.mark.asyncio
async def test_list_comments_sorted_by_latest(
    auth_client: AsyncClient, published_capsule_for_comments: dict
):
    """List comments sorted by latest (created_at desc)."""
    # Create multiple comments
    for i in range(3):
        await auth_client.post(
            "/api/v1/comments",
            json={
                "capsule_id": published_capsule_for_comments["id"],
                "content": f"Comment {i}",
            },
        )

    response = await auth_client.get(
        f"/api/v1/comments?capsule_id={published_capsule_for_comments['id']}&sort_by=latest"
    )
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] == 3
    # Comments should be in reverse order (latest first)
    contents = [item["content"] for item in data["items"]]
    assert contents == ["Comment 2", "Comment 1", "Comment 0"]


@pytest.mark.asyncio
async def test_list_comments_sorted_by_top(
    auth_client: AsyncClient, published_capsule_for_comments: dict
):
    """List comments sorted by top (currently same as latest for comments)."""
    # Create comments
    for i in range(2):
        await auth_client.post(
            "/api/v1/comments",
            json={
                "capsule_id": published_capsule_for_comments["id"],
                "content": f"Top comment {i}",
            },
        )

    response = await auth_client.get(
        f"/api/v1/comments?capsule_id={published_capsule_for_comments['id']}&sort_by=top"
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2


@pytest.mark.asyncio
async def test_comment_content_max_length_500(
    auth_client: AsyncClient, published_capsule_for_comments: dict
):
    """Comment content over 500 chars returns 422 validation error."""
    long_content = "x" * 501
    response = await auth_client.post(
        "/api/v1/comments",
        json={
            "capsule_id": published_capsule_for_comments["id"],
            "content": long_content,
        },
    )
    assert response.status_code == 422


# --- Additional tests ---


@pytest.mark.asyncio
async def test_create_comment_requires_auth(client: AsyncClient):
    """Creating comment requires authentication."""
    # Create a user and capsule directly via unauthenticated client won't work
    # Instead, we just test that posting to /comments without auth returns 401
    response = await client.post(
        "/api/v1/comments",
        json={
            "capsule_id": 1,  # Dummy capsule_id, auth check should happen first
            "content": "Anonymous comment",
        },
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_create_comment_invalid_parent_returns_400(
    auth_client: AsyncClient, published_capsule_for_comments: dict
):
    """Reply with invalid parent_id returns 400."""
    response = await auth_client.post(
        "/api/v1/comments",
        json={
            "capsule_id": published_capsule_for_comments["id"],
            "content": "Reply to non-existent comment",
            "parent_id": 99999,
        },
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "INVALID_PARENT"


@pytest.mark.asyncio
async def test_create_comment_parent_from_different_capsule_returns_400(
    auth_client: AsyncClient, published_capsule_for_comments: dict
):
    """Reply with parent_id from different capsule returns 400."""
    # Create another capsule
    create_resp = await auth_client.post(
        "/api/v1/capsules",
        json={
            "title": "Another Capsule",
            "content": "Another content",
            "latitude": 40.0,
            "longitude": 117.0,
            "visibility": "public",
            "unlock_type": "none",
        },
    )
    assert create_resp.status_code == 201
    another_capsule_id = create_resp.json()["id"]
    await auth_client.post(f"/api/v1/capsules/{another_capsule_id}/publish")

    # Create comment on original capsule
    root_resp = await auth_client.post(
        "/api/v1/comments",
        json={
            "capsule_id": published_capsule_for_comments["id"],
            "content": "Comment on original",
        },
    )
    root_id = root_resp.json()["id"]

    # Try to create reply on different capsule with this parent_id
    reply_resp = await auth_client.post(
        "/api/v1/comments",
        json={
            "capsule_id": another_capsule_id,
            "content": "Invalid cross-capsule reply",
            "parent_id": root_id,
        },
    )
    assert reply_resp.status_code == 400
    assert reply_resp.json()["detail"]["code"] == "INVALID_PARENT"


@pytest.mark.asyncio
async def test_list_comments_paginated(
    auth_client: AsyncClient, published_capsule_for_comments: dict
):
    """List comments supports pagination."""
    # Create multiple comments
    for i in range(5):
        await auth_client.post(
            "/api/v1/comments",
            json={
                "capsule_id": published_capsule_for_comments["id"],
                "content": f"Paged comment {i}",
            },
        )

    # Get page 1 with size 2
    response = await auth_client.get(
        f"/api/v1/comments?capsule_id={published_capsule_for_comments['id']}&page=1&page_size=2"
    )
    assert response.status_code == 200
    data = response.json()
    assert data["page"] == 1
    assert data["page_size"] == 2
    assert len(data["items"]) == 2
    assert data["total"] == 5


@pytest.mark.asyncio
async def test_list_comments_includes_nested_replies(
    auth_client: AsyncClient, published_capsule_for_comments: dict
):
    """List comments includes nested replies in response."""
    # Create root comment
    root_resp = await auth_client.post(
        "/api/v1/comments",
        json={
            "capsule_id": published_capsule_for_comments["id"],
            "content": "Root comment",
        },
    )
    root_id = root_resp.json()["id"]

    # Create replies
    for i in range(2):
        await auth_client.post(
            "/api/v1/comments",
            json={
                "capsule_id": published_capsule_for_comments["id"],
                "content": f"Reply {i}",
                "parent_id": root_id,
            },
        )

    response = await auth_client.get(
        f"/api/v1/comments?capsule_id={published_capsule_for_comments['id']}"
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1  # Only root comment in main list
    assert len(data["items"][0]["replies"]) == 2
    assert data["items"][0]["replies"][0]["parent_id"] == root_id


@pytest.mark.asyncio
async def test_list_comments_requires_capsule_id(auth_client: AsyncClient):
    """List comments requires capsule_id parameter."""
    response = await auth_client.get("/api/v1/comments")
    assert response.status_code == 422  # Missing required parameter


@pytest.mark.asyncio
async def test_create_comment_on_unlocked_capsule(
    auth_client: AsyncClient, unlocked_capsule_for_comments: dict
):
    """Comment on an unlocked capsule works."""
    response = await auth_client.post(
        "/api/v1/comments",
        json={
            "capsule_id": unlocked_capsule_for_comments["id"],
            "content": "Comment on unlocked capsule",
        },
    )
    assert response.status_code == 201


@pytest.mark.asyncio
async def test_comment_on_deleted_capsule_returns_404(
    auth_client: AsyncClient, published_capsule_for_comments: dict
):
    """Comment on soft-deleted capsule returns 404."""
    # Soft delete the capsule
    async with engine.begin() as conn:
        await conn.execute(
            text("UPDATE capsules SET is_deleted = true WHERE id = :id"),
            {"id": published_capsule_for_comments["id"]},
        )

    response = await auth_client.post(
        "/api/v1/comments",
        json={
            "capsule_id": published_capsule_for_comments["id"],
            "content": "Comment on deleted",
        },
    )
    assert response.status_code == 404
