"""
Phase 7: Social & Friends - Like API Tests
Tests SOCL-01 like toggle endpoint.
"""
import pytest
from httpx import AsyncClient
from sqlalchemy import text

from app.database import engine
from app.models.capsule import CapsuleStatus, UnlockType, Visibility


@pytest.fixture
async def published_capsule(auth_client: AsyncClient) -> dict:
    """Create and publish a public capsule for like tests."""
    response = await auth_client.post(
        "/api/v1/capsules",
        json={
            "title": "Like Test Capsule",
            "content": "Content to be liked",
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
async def unlocked_capsule(auth_client: AsyncClient) -> dict:
    """Create, publish, and unlock a public capsule for like tests."""
    response = await auth_client.post(
        "/api/v1/capsules",
        json={
            "title": "Unlocked Capsule",
            "content": "Content for unlocked capsule",
            "latitude": 31.2844,
            "longitude": 121.2147,
            "visibility": "public",
            "unlock_type": "none",
        },
    )
    assert response.status_code == 201
    capsule_id = response.json()["id"]

    # Publish the capsule
    await auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")

    # Set status to unlocked directly
    async with engine.begin() as conn:
        await conn.execute(
            text("UPDATE capsules SET status = :status WHERE id = :id"),
            {"status": CapsuleStatus.unlocked.value, "id": capsule_id},
        )

    return {"id": capsule_id}


# --- SOCL-01: Toggle like (POST /likes/{capsule_id}) ---


@pytest.mark.asyncio
async def test_toggle_like_creates_like(auth_client: AsyncClient, unlocked_capsule: dict):
    """Liking an unlocked public capsule returns {liked: true, likes_count: N+1}."""
    response = await auth_client.post(f"/api/v1/likes/{unlocked_capsule['id']}")
    assert response.status_code == 200
    data = response.json()
    assert data["liked"] is True
    assert data["likes_count"] == 1


@pytest.mark.asyncio
async def test_toggle_unlike_removes_like(auth_client: AsyncClient, unlocked_capsule: dict):
    """Unliking a previously liked capsule returns {liked: false, likes_count: N-1}."""
    # First, like the capsule
    like_resp = await auth_client.post(f"/api/v1/likes/{unlocked_capsule['id']}")
    assert like_resp.status_code == 200
    assert like_resp.json()["liked"] is True
    assert like_resp.json()["likes_count"] == 1

    # Now, unlike (toggle)
    unlike_resp = await auth_client.post(f"/api/v1/likes/{unlocked_capsule['id']}")
    assert unlike_resp.status_code == 200
    data = unlike_resp.json()
    assert data["liked"] is False
    assert data["likes_count"] == 0


@pytest.mark.asyncio
async def test_like_nonexistent_capsule_returns_404(auth_client: AsyncClient):
    """Liking non-existent capsule returns 404."""
    response = await auth_client.post("/api/v1/likes/99999")
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "CAPSULE_NOT_FOUND"


@pytest.mark.asyncio
async def test_like_draft_capsule_returns_404(auth_client: AsyncClient):
    """Liking draft (not published) capsule returns 404."""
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

    # Try to like (not published) - should fail
    response = await auth_client.post(f"/api/v1/likes/{capsule_id}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_like_requires_auth(client: AsyncClient):
    """Liking a capsule requires authentication."""
    # Create capsule via direct DB insert (not using auth_client fixture)
    # to avoid cookie contamination
    from geoalchemy2 import WKTElement

    from app.database import AsyncSession, engine
    from app.models.capsule import Capsule as CapsuleModel

    async with AsyncSession(engine) as db:
        capsule = CapsuleModel(
            title="Test Capsule",
            content="Content",
            location=WKTElement("POINT(121.2147 31.2844)", srid=4326),  # Tongji University Jiading Campus
            visibility=Visibility.public,
            status=CapsuleStatus.unlocked,
            unlock_type=UnlockType.none,
        )
        db.add(capsule)
        await db.commit()
        await db.refresh(capsule)
        capsule_id = capsule.id

    # Use unauthenticated client
    response = await client.post(f"/api/v1/likes/{capsule_id}")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_like_published_capsule(auth_client: AsyncClient, published_capsule: dict):
    """Liking a published (not yet unlocked) capsule should work."""
    response = await auth_client.post(f"/api/v1/likes/{published_capsule['id']}")
    assert response.status_code == 200
    data = response.json()
    assert data["liked"] is True
    assert data["likes_count"] == 1


@pytest.mark.asyncio
async def test_creator_can_like_own_capsule(auth_client: AsyncClient, unlocked_capsule: dict):
    """Per D-11: Creator can like their own capsule."""
    # unlocked_capsule is created by auth_client, so they're the creator
    response = await auth_client.post(f"/api/v1/likes/{unlocked_capsule['id']}")
    assert response.status_code == 200
    data = response.json()
    assert data["liked"] is True


@pytest.mark.asyncio
async def test_like_private_capsule_by_non_owner_returns_404(
    auth_client: AsyncClient, second_auth_client: AsyncClient
):
    """Liking a private capsule by non-owner returns 404."""
    # Create private capsule with owner
    create_resp = await auth_client.post(
        "/api/v1/capsules",
        json={
            "title": "Private Capsule",
            "content": "Private content",
            "latitude": 31.2844,
            "longitude": 121.2147,
            "visibility": "private",
            "unlock_type": "none",
        },
    )
    assert create_resp.status_code == 201
    capsule_id = create_resp.json()["id"]

    # Publish (but it's still private visibility)
    await auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")

    # Non-owner tries to like - should fail
    response = await second_auth_client.post(f"/api/v1/likes/{capsule_id}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_likes_count_increments_atomically(
    auth_client: AsyncClient, second_auth_client: AsyncClient, unlocked_capsule: dict
):
    """Verify likes_count increments atomically."""
    # First user likes
    resp1 = await auth_client.post(f"/api/v1/likes/{unlocked_capsule['id']}")
    assert resp1.json()["likes_count"] == 1

    # Second user likes
    resp2 = await second_auth_client.post(f"/api/v1/likes/{unlocked_capsule['id']}")
    assert resp2.json()["likes_count"] == 2


@pytest.mark.asyncio
async def test_likes_count_decrements_on_unlike(auth_client: AsyncClient, unlocked_capsule: dict):
    """Verify likes_count decrements when user unlikes."""
    # Like first
    like_resp = await auth_client.post(f"/api/v1/likes/{unlocked_capsule['id']}")
    assert like_resp.json()["likes_count"] == 1

    # Unlike
    unlike_resp = await auth_client.post(f"/api/v1/likes/{unlocked_capsule['id']}")
    assert unlike_resp.json()["likes_count"] == 0

    # Like again
    like_again_resp = await auth_client.post(f"/api/v1/likes/{unlocked_capsule['id']}")
    assert like_again_resp.json()["likes_count"] == 1
