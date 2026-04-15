"""
Phase 3: Capsule Core - Test Suite
Tests CAPS-01 through CAPS-07 and MNG-01 through MNG-03.
"""
import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.capsule import CapsuleStatus

# --- CAPS-01: Create capsule at GPS location (GCJ-02) ---


@pytest.mark.asyncio
async def test_create_capsule(auth_client: AsyncClient):
    """Create capsule at GPS location. Per D-01: created as draft."""
    response = await auth_client.post(
        "/api/v1/capsules",
        json={
            "title": "Test Capsule",
            "content": "Test content",
            "latitude": 31.2844,
            "longitude": 121.2147,
            "geofence_radius": 100.0,
            "visibility": "private",
            "unlock_type": "none",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Test Capsule"
    assert data["status"] == "draft"
    assert "id" in data


@pytest.mark.asyncio
async def test_create_capsule_requires_auth(client: AsyncClient):
    """Creating capsule requires authentication."""
    response = await client.post(
        "/api/v1/capsules",
        json={"title": "Test", "latitude": 0, "longitude": 0},
    )
    assert response.status_code == 401


# --- CAPS-02: Text content (2000 chars) ---


@pytest.mark.asyncio
async def test_content_validation(auth_client: AsyncClient):
    """Title 200 chars, content 2000 chars. Per D-29, D-30."""
    # Title max 200
    long_title = "x" * 201
    response = await auth_client.post(
        "/api/v1/capsules",
        json={"title": long_title, "latitude": 0, "longitude": 0},
    )
    assert response.status_code == 422

    # Title max 200 - valid
    valid_title = "x" * 200
    response = await auth_client.post(
        "/api/v1/capsules",
        json={"title": valid_title, "latitude": 0, "longitude": 0},
    )
    assert response.status_code == 201

    # Content max 2000
    long_content = "x" * 2001
    response = await auth_client.post(
        "/api/v1/capsules",
        json={"title": "Valid", "content": long_content, "latitude": 0, "longitude": 0},
    )
    assert response.status_code == 422

    # Content max 2000 - valid
    valid_content = "x" * 2000
    response = await auth_client.post(
        "/api/v1/capsules",
        json={"title": "Valid", "content": valid_content, "latitude": 0, "longitude": 0},
    )
    assert response.status_code == 201


# --- CAPS-03: Title and tags ---


@pytest.mark.asyncio
async def test_title_tags_validation(auth_client: AsyncClient):
    """Title and tags validation. Per D-26: max 10 tags."""
    # Tags max 10
    response = await auth_client.post(
        "/api/v1/capsules",
        json={
            "title": "Test",
            "latitude": 0,
            "longitude": 0,
            "tags": ["t1", "t2", "t3", "t4", "t5", "t6", "t7", "t8", "t9", "t10", "t11"],
        },
    )
    assert response.status_code == 422

    # Tags max 10 - valid
    response = await auth_client.post(
        "/api/v1/capsules",
        json={
            "title": "Test",
            "latitude": 0,
            "longitude": 0,
            "tags": ["t1", "t2", "t3", "t4", "t5", "t6", "t7", "t8", "t9", "t10"],
        },
    )
    assert response.status_code == 201


# --- CAPS-07: Geofence radius 100-1000m ---


@pytest.mark.asyncio
async def test_geofence_validation(auth_client: AsyncClient):
    """Geofence radius 100-1000m. Per D-09, D-10."""
    # Below minimum
    response = await auth_client.post(
        "/api/v1/capsules",
        json={"title": "Test", "latitude": 0, "longitude": 0, "geofence_radius": 50.0},
    )
    assert response.status_code == 422

    # Above maximum
    response = await auth_client.post(
        "/api/v1/capsules",
        json={"title": "Test", "latitude": 0, "longitude": 0, "geofence_radius": 1500.0},
    )
    assert response.status_code == 422

    # Valid range
    response = await auth_client.post(
        "/api/v1/capsules",
        json={"title": "Test", "latitude": 0, "longitude": 0, "geofence_radius": 500.0},
    )
    assert response.status_code == 201


# --- CAPS-04: Visibility options ---


@pytest.mark.asyncio
async def test_visibility_options(auth_client: AsyncClient):
    """Visibility: private/friends/public. Per D-15."""
    for visibility in ["private", "friends", "public"]:
        response = await auth_client.post(
            "/api/v1/capsules",
            json={
                "title": "Test",
                "latitude": 0,
                "longitude": 0,
                "visibility": visibility,
            },
        )
        assert response.status_code == 201
        assert response.json()["visibility"] == visibility


# --- CAPS-05: Unlock conditions ---


@pytest.mark.asyncio
async def test_unlock_conditions(auth_client: AsyncClient):
    """Unlock conditions: time/location/none. Per D-12, D-13, D-14."""
    from datetime import datetime, timedelta

    # unlock_type = "none"
    response = await auth_client.post(
        "/api/v1/capsules",
        json={
            "title": "Test",
            "latitude": 0,
            "longitude": 0,
            "unlock_type": "none",
        },
    )
    assert response.status_code == 201

    # unlock_type = "time" requires unlock_at
    future_time = (datetime.utcnow() + timedelta(days=30)).isoformat()
    response = await auth_client.post(
        "/api/v1/capsules",
        json={
            "title": "Test",
            "latitude": 0,
            "longitude": 0,
            "unlock_type": "time",
            "unlock_at": future_time,
        },
    )
    assert response.status_code == 201

    # unlock_type = "location"
    response = await auth_client.post(
        "/api/v1/capsules",
        json={
            "title": "Test",
            "latitude": 0,
            "longitude": 0,
            "unlock_type": "location",
        },
    )
    assert response.status_code == 201


# --- CAPS-06: Draft workflow ---


@pytest.mark.asyncio
async def test_draft_workflow(auth_client: AsyncClient):
    """Draft save and publish. Per D-01, D-02, D-06."""
    # Create - should be draft
    create_resp = await auth_client.post(
        "/api/v1/capsules",
        json={"title": "Draft Test", "latitude": 0, "longitude": 0},
    )
    assert create_resp.status_code == 201
    assert create_resp.json()["status"] == "draft"
    capsule_id = create_resp.json()["id"]

    # List drafts only
    drafts_resp = await auth_client.get("/api/v1/capsules?status=draft")
    assert drafts_resp.status_code == 200
    assert any(c["id"] == capsule_id for c in drafts_resp.json()["items"])

    # Publish
    publish_resp = await auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")
    assert publish_resp.status_code == 200
    assert publish_resp.json()["status"] == "published"

    # List published
    published_resp = await auth_client.get("/api/v1/capsules?status=published")
    assert published_resp.status_code == 200
    assert any(c["id"] == capsule_id for c in published_resp.json()["items"])


# --- MNG-01: Edit before unlock ---


@pytest.mark.asyncio
async def test_edit_before_unlock(auth_client: AsyncClient):
    """Update capsule before unlock. Per D-17."""
    create_resp = await auth_client.post(
        "/api/v1/capsules",
        json={"title": "Original", "latitude": 0, "longitude": 0},
    )
    capsule_id = create_resp.json()["id"]

    update_resp = await auth_client.patch(
        f"/api/v1/capsules/{capsule_id}",
        json={"title": "Updated"},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["title"] == "Updated"


# --- MNG-02: Soft delete ---


@pytest.mark.asyncio
async def test_soft_delete(auth_client: AsyncClient):
    """Soft delete capsule. Per D-23, D-24."""
    create_resp = await auth_client.post(
        "/api/v1/capsules",
        json={"title": "To Delete", "latitude": 0, "longitude": 0},
    )
    capsule_id = create_resp.json()["id"]

    delete_resp = await auth_client.delete(f"/api/v1/capsules/{capsule_id}")
    assert delete_resp.status_code == 200
    assert delete_resp.json()["code"] == "CAPSULE_DELETED"

    # Verify not in list
    list_resp = await auth_client.get("/api/v1/capsules")
    assert not any(c["id"] == capsule_id for c in list_resp.json()["items"])

    # Verify 409 on re-delete
    delete_again = await auth_client.delete(f"/api/v1/capsules/{capsule_id}")
    assert delete_again.status_code == 409
    assert delete_again.json()["detail"]["code"] == "ALREADY_DELETED"


@pytest.mark.asyncio
async def test_delete_not_owner_returns_403(auth_client: AsyncClient, second_auth_client: AsyncClient):
    """Deleting another user's capsule returns 403."""
    create_resp = await auth_client.post(
        "/api/v1/capsules",
        json={"title": "Test", "latitude": 0, "longitude": 0},
    )
    capsule_id = create_resp.json()["id"]

    delete_resp = await second_auth_client.delete(f"/api/v1/capsules/{capsule_id}")
    assert delete_resp.status_code == 403
    assert delete_resp.json()["detail"]["code"] == "NOT_OWNER"


@pytest.mark.asyncio
async def test_statistics(auth_client: AsyncClient):
    """View access statistics. Per MNG-03, D-20, D-21."""
    create_resp = await auth_client.post(
        "/api/v1/capsules",
        json={"title": "Stats Test", "latitude": 0, "longitude": 0},
    )
    capsule_id = create_resp.json()["id"]

    stats_resp = await auth_client.get(f"/api/v1/capsules/{capsule_id}/stats")
    assert stats_resp.status_code == 200
    data = stats_resp.json()
    assert data["capsule_id"] == capsule_id
    assert data["stats"]["views_count"] == 0
    assert data["stats"]["likes_count"] == 0
    assert data["stats"]["unlocks_count"] == 0


# --- D-19: Unlocked capsule editing protection ---


@pytest.mark.asyncio
async def test_update_unlocked_capsule_returns_403(auth_client: AsyncClient):
    """Updating unlocked capsule returns 403 with code CAPSULE_UNLOCKED. Per D-19."""
    from app.database import engine

    # Create capsule via API
    create_resp = await auth_client.post(
        "/api/v1/capsules",
        json={"title": "Test", "latitude": 0, "longitude": 0},
    )
    assert create_resp.status_code == 201
    capsule_id = create_resp.json()["id"]

    # Directly set status to unlocked in DB (simulating Phase 5 unlock)
    # This bypasses the API to test the edit protection logic
    async with engine.begin() as conn:
        await conn.execute(
            text("UPDATE capsules SET status = :status WHERE id = :id"),
            {"status": CapsuleStatus.unlocked.value, "id": capsule_id},
        )

    # Try to update - must return 403 with CAPSULE_UNLOCKED
    update_resp = await auth_client.patch(
        f"/api/v1/capsules/{capsule_id}",
        json={"title": "Hacked"},
    )
    assert update_resp.status_code == 403
    # Check error code in response
    error_data = update_resp.json()
    assert error_data["detail"]["code"] == "CAPSULE_UNLOCKED", f"Expected CAPSULE_UNLOCKED, got {error_data['detail'].get('code')}"


# --- Additional ownership tests ---


@pytest.mark.asyncio
async def test_get_capsule_not_owner_returns_403(auth_client: AsyncClient, second_auth_client: AsyncClient):
    """Getting another user's capsule returns 403."""
    # Create with first user
    create_resp = await auth_client.post(
        "/api/v1/capsules",
        json={"title": "Test", "latitude": 0, "longitude": 0},
    )
    capsule_id = create_resp.json()["id"]

    # Try to get with second user
    get_resp = await second_auth_client.get(f"/api/v1/capsules/{capsule_id}")
    assert get_resp.status_code == 403
    assert get_resp.json()["detail"]["code"] == "NOT_OWNER"


@pytest.mark.asyncio
async def test_update_not_owner_returns_403(auth_client: AsyncClient, second_auth_client: AsyncClient):
    """Updating another user's capsule returns 403."""
    # Create with first user
    create_resp = await auth_client.post(
        "/api/v1/capsules",
        json={"title": "Test", "latitude": 0, "longitude": 0},
    )
    capsule_id = create_resp.json()["id"]

    # Try to update with second user
    update_resp = await second_auth_client.patch(
        f"/api/v1/capsules/{capsule_id}",
        json={"title": "Hacked"},
    )
    assert update_resp.status_code == 403
    assert update_resp.json()["detail"]["code"] == "NOT_OWNER"


@pytest.mark.asyncio
async def test_publish_not_owner_returns_403(auth_client: AsyncClient, second_auth_client: AsyncClient):
    """Publishing another user's capsule returns 403."""
    # Create with first user
    create_resp = await auth_client.post(
        "/api/v1/capsules",
        json={"title": "Test", "latitude": 0, "longitude": 0},
    )
    capsule_id = create_resp.json()["id"]

    # Try to publish with second user
    publish_resp = await second_auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")
    assert publish_resp.status_code == 403
    assert publish_resp.json()["detail"]["code"] == "NOT_OWNER"


@pytest.mark.asyncio
async def test_publish_already_published_returns_400(auth_client: AsyncClient):
    """Publishing an already published capsule returns 400."""
    # Create and publish
    create_resp = await auth_client.post(
        "/api/v1/capsules",
        json={"title": "Test", "latitude": 0, "longitude": 0},
    )
    capsule_id = create_resp.json()["id"]

    publish_resp = await auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")
    assert publish_resp.status_code == 200

    # Try to publish again
    publish_again = await auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")
    assert publish_again.status_code == 400
    assert publish_again.json()["detail"]["code"] == "INVALID_STATUS"


@pytest.mark.asyncio
async def test_get_capsule_not_found_returns_404(auth_client: AsyncClient):
    """Getting non-existent capsule returns 404."""
    get_resp = await auth_client.get("/api/v1/capsules/99999")
    assert get_resp.status_code == 404
    assert get_resp.json()["detail"]["code"] == "CAPSULE_NOT_FOUND"


@pytest.mark.asyncio
async def test_update_capsule_not_found_returns_404(auth_client: AsyncClient):
    """Updating non-existent capsule returns 404."""
    update_resp = await auth_client.patch(
        "/api/v1/capsules/99999",
        json={"title": "Updated"},
    )
    assert update_resp.status_code == 404
    assert update_resp.json()["detail"]["code"] == "CAPSULE_NOT_FOUND"


@pytest.mark.asyncio
async def test_delete_capsule_not_found_returns_404(auth_client: AsyncClient):
    """Deleting non-existent capsule returns 404."""
    delete_resp = await auth_client.delete("/api/v1/capsules/99999")
    assert delete_resp.status_code == 404
    assert delete_resp.json()["detail"]["code"] == "CAPSULE_NOT_FOUND"


# --- Pagination validation (03-06 gap closure) ---


@pytest.mark.asyncio
async def test_list_capsules_page_zero_returns_422(auth_client: AsyncClient):
    """Page parameter must be >= 1. Returns 422 for page=0."""
    response = await auth_client.get("/api/v1/capsules?page=0")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_list_capsules_page_negative_returns_422(auth_client: AsyncClient):
    """Page parameter must be >= 1. Returns 422 for page=-1."""
    response = await auth_client.get("/api/v1/capsules?page=-1")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_list_capsules_page_exceeds_max_returns_422(auth_client: AsyncClient):
    """Page parameter must be <= 100. Returns 422 for page=101."""
    response = await auth_client.get("/api/v1/capsules?page=101")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_list_capsules_page_size_zero_returns_422(auth_client: AsyncClient):
    """Page_size parameter must be >= 1. Returns 422 for page_size=0."""
    response = await auth_client.get("/api/v1/capsules?page_size=0")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_list_capsules_page_size_exceeds_max_returns_422(auth_client: AsyncClient):
    """Page_size parameter must be <= 100. Returns 422 for page_size=101."""
    response = await auth_client.get("/api/v1/capsules?page_size=101")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_list_capsules_valid_pagination_succeeds(auth_client: AsyncClient):
    """Valid pagination parameters should return 200."""
    response = await auth_client.get("/api/v1/capsules?page=1&page_size=20")
    assert response.status_code == 200


# --- UNLK-03: Public unlocked capsule content visibility ---


@pytest.mark.asyncio
async def test_public_capsule_non_owner_sees_full_content(
    auth_client: AsyncClient, second_auth_client: AsyncClient
):
    """Non-owner viewing public capsule sees full content. Per UNLK-03."""
    # Create public capsule with owner
    create_resp = await auth_client.post(
        "/api/v1/capsules",
        json={
            "title": "Public Test",
            "content": "Full visible content for non-owner",
            "latitude": 31.2844,
            "longitude": 121.2147,
            "visibility": "public",
            "unlock_type": "none",
        },
    )
    assert create_resp.status_code == 201
    capsule_id = create_resp.json()["id"]

    # Publish the capsule
    await auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")

    # Non-owner accesses the capsule
    get_resp = await second_auth_client.get(f"/api/v1/capsules/{capsule_id}")
    assert get_resp.status_code == 200
    data = get_resp.json()
    assert data["content"] == "Full visible content for non-owner"


# --- MAP-03: Timeline sort_by parameter ---


class TestListCapsulesSortBy:
    """Test GET /capsules sort_by parameter (MAP-03 / D-19, D-20)."""

    @pytest.mark.asyncio
    async def test_sort_by_created_at(self, auth_client: AsyncClient):
        """Default sort by created_at returns newest first."""
        response = await auth_client.get(
            "/api/v1/capsules",
            params={"sort_by": "created_at"},
        )
        assert response.status_code == 200
        data = response.json()
        items = data["items"]
        if len(items) >= 2:
            dates = [item["created_at"] for item in items]
            assert dates == sorted(dates, reverse=True)

    @pytest.mark.asyncio
    async def test_sort_by_unlock_at(self, auth_client: AsyncClient):
        """Sort by unlock_at returns those with unlock_at set first."""
        response = await auth_client.get(
            "/api/v1/capsules",
            params={"sort_by": "unlock_at"},
        )
        assert response.status_code == 200
        # Should not error with valid sort_by

    @pytest.mark.asyncio
    async def test_sort_by_invalid_defaults_to_created_at(self, auth_client: AsyncClient):
        """Invalid sort_by value defaults to created_at."""
        response = await auth_client.get(
            "/api/v1/capsules",
            params={"sort_by": "invalid_field"},
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_default_sort_is_created_at(self, auth_client: AsyncClient):
        """No sort_by parameter defaults to created_at."""
        response = await auth_client.get("/api/v1/capsules")
        assert response.status_code == 200


# --- FRND-01, FRND-02, D-24: Friends visibility in capsule detail and list ---


class TestFriendsVisibilityCapsules:
    """Test friends-only visibility filtering for capsule detail and list."""

    @pytest.mark.asyncio
    async def test_get_friends_capsule_as_friend_returns_capsule(
        self, auth_client: AsyncClient, second_auth_client: AsyncClient
    ):
        """Friend can access friends-only capsule detail. Per FRND-01."""
        from geoalchemy2 import WKTElement

        from app.database import engine
        from app.models.capsule import Capsule, CapsuleStatus, UnlockType, Visibility
        from app.models.friendship import Friendship, FriendshipStatus

        # Get user IDs
        resp1 = await auth_client.get("/api/v1/users/me")
        user1_id = resp1.json()["id"]
        resp2 = await second_auth_client.get("/api/v1/users/me")
        user2_id = resp2.json()["id"]

        # Create accepted friendship and friends-only capsule
        async with engine.begin() as conn:
            from sqlalchemy import text

            # Create friendship
            result = await conn.execute(
                text(
                    "INSERT INTO friendships (requester_id, accepter_id, status) "
                    "VALUES (:r, :a, :s) RETURNING id"
                ),
                {"r": user1_id, "a": user2_id, "s": FriendshipStatus.accepted.value},
            )

            # Create capsule
            result = await conn.execute(
                text(
                    "INSERT INTO capsules "
                    "(title, content, location, visibility, status, unlock_type, creator_id) "
                    "VALUES (:t, :c, ST_SetSRID(ST_MakePoint(:lng, :lat), 4326), :v, :st, :ut, :cr) "
                    "RETURNING id"
                ),
                {
                    "t": "Friends Capsule",
                    "c": "Secret friend content",
                    "lat": 31.2844,
                    "lng": 121.2147,
                    "v": Visibility.friends.value,
                    "st": CapsuleStatus.published.value,
                    "ut": UnlockType.none.value,
                    "cr": user1_id,
                },
            )
            capsule_id = result.scalar()

        # Friend accesses the capsule
        response = await second_auth_client.get(f"/api/v1/capsules/{capsule_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Friends Capsule"
        assert data["content"] == "Secret friend content"

    @pytest.mark.asyncio
    async def test_get_friends_capsule_as_non_friend_returns_403(
        self, auth_client: AsyncClient, second_auth_client: AsyncClient
    ):
        """Non-friend cannot access friends-only capsule. Per FRND-02."""
        from geoalchemy2 import WKTElement

        from app.database import engine
        from app.models.capsule import Capsule, CapsuleStatus, UnlockType, Visibility

        # Get user ID
        resp1 = await auth_client.get("/api/v1/users/me")
        user1_id = resp1.json()["id"]

        # Create friends-only capsule without friendship
        async with engine.begin() as conn:
            from sqlalchemy import text

            result = await conn.execute(
                text(
                    "INSERT INTO capsules "
                    "(title, content, location, visibility, status, unlock_type, creator_id) "
                    "VALUES (:t, :c, ST_SetSRID(ST_MakePoint(:lng, :lat), 4326), :v, :st, :ut, :cr) "
                    "RETURNING id"
                ),
                {
                    "t": "Friends Only",
                    "c": "Secret content",
                    "lat": 31.2844,
                    "lng": 121.2147,
                    "v": Visibility.friends.value,
                    "st": CapsuleStatus.published.value,
                    "ut": UnlockType.none.value,
                    "cr": user1_id,
                },
            )
            capsule_id = result.scalar()

        # Non-friend tries to access
        response = await second_auth_client.get(f"/api/v1/capsules/{capsule_id}")
        assert response.status_code == 403
        assert response.json()["detail"]["code"] == "NOT_FRIEND"

    @pytest.mark.asyncio
    async def test_get_private_capsule_as_bookmarked_user_returns_capsule(
        self, auth_client: AsyncClient, second_auth_client: AsyncClient
    ):
        """Bookmarked user can access private capsule. Per D-24."""
        from app.database import engine
        from app.models.capsule import Capsule, CapsuleStatus, UnlockType, Visibility

        # Get user IDs
        resp1 = await auth_client.get("/api/v1/users/me")
        user1_id = resp1.json()["id"]
        resp2 = await second_auth_client.get("/api/v1/users/me")
        user2_id = resp2.json()["id"]

        # Create private capsule and bookmark
        async with engine.begin() as conn:
            from sqlalchemy import text

            # Create capsule
            result = await conn.execute(
                text(
                    "INSERT INTO capsules "
                    "(title, content, location, visibility, status, unlock_type, creator_id) "
                    "VALUES (:t, :c, ST_SetSRID(ST_MakePoint(:lng, :lat), 4326), :v, :st, :ut, :cr) "
                    "RETURNING id"
                ),
                {
                    "t": "Private Bookmarked",
                    "c": "Bookmarked content",
                    "lat": 31.2844,
                    "lng": 121.2147,
                    "v": Visibility.private.value,
                    "st": CapsuleStatus.published.value,
                    "ut": UnlockType.none.value,
                    "cr": user1_id,
                },
            )
            capsule_id = result.scalar()

            # Create bookmark
            await conn.execute(
                text(
                    "INSERT INTO bookmarks (user_id, capsule_id) VALUES (:u, :c)"
                ),
                {"u": user2_id, "c": capsule_id},
            )

        # Bookmarked user can access private capsule
        response = await second_auth_client.get(f"/api/v1/capsules/{capsule_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Private Bookmarked"

    @pytest.mark.asyncio
    async def test_timeline_shows_friends_capsules_for_friend(
        self, auth_client: AsyncClient, second_auth_client: AsyncClient
    ):
        """Timeline shows friends-only capsules from friends. Per FRND-02."""
        # Note: The list endpoint returns only user's own capsules by default
        # Friends capsules appear on MAP, not timeline.
        # This test is a placeholder for future friend-feed feature.
        pass

    @pytest.mark.asyncio
    async def test_timeline_hides_friends_capsules_for_non_friend(
        self, auth_client: AsyncClient, second_auth_client: AsyncClient
    ):
        """Non-friend cannot see friends-only capsules. Per FRND-01."""
        from app.database import engine
        from app.models.capsule import Capsule, CapsuleStatus, UnlockType, Visibility

        # Get user ID
        resp1 = await auth_client.get("/api/v1/users/me")
        user1_id = resp1.json()["id"]

        # Create friends-only capsule
        async with engine.begin() as conn:
            from sqlalchemy import text

            result = await conn.execute(
                text(
                    "INSERT INTO capsules "
                    "(title, content, location, visibility, status, unlock_type, creator_id) "
                    "VALUES (:t, :c, ST_SetSRID(ST_MakePoint(:lng, :lat), 4326), :v, :st, :ut, :cr) "
                    "RETURNING id"
                ),
                {
                    "t": "Hidden Friends Capsule",
                    "c": "Hidden content",
                    "lat": 31.2844,
                    "lng": 121.2147,
                    "v": Visibility.friends.value,
                    "st": CapsuleStatus.published.value,
                    "ut": UnlockType.none.value,
                    "cr": user1_id,
                },
            )
            capsule_id = result.scalar()

        # Non-friend tries to access via detail endpoint
        response = await second_auth_client.get(f"/api/v1/capsules/{capsule_id}")
        assert response.status_code == 403


# --- Visibility update tests (Task 3) ---


class TestVisibilityUpdate:
    """Test visibility update in PATCH /capsules/{id}."""

    @pytest.mark.asyncio
    async def test_update_visibility_public_to_friends(
        self, auth_client: AsyncClient
    ):
        """Owner can change visibility from public to friends. Per FRND-03."""
        # Create public capsule
        create_resp = await auth_client.post(
            "/api/v1/capsules",
            json={
                "title": "Public to Friends",
                "latitude": 31.2844,
                "longitude": 121.2147,
                "visibility": "public",
            },
        )
        assert create_resp.status_code == 201
        capsule_id = create_resp.json()["id"]

        # Update to friends
        update_resp = await auth_client.patch(
            f"/api/v1/capsules/{capsule_id}",
            json={"visibility": "friends"},
        )
        assert update_resp.status_code == 200
        assert update_resp.json()["visibility"] == "friends"

    @pytest.mark.asyncio
    async def test_update_visibility_friends_to_private(
        self, auth_client: AsyncClient
    ):
        """Owner can change visibility from friends to private. Per D-23."""
        # Create friends capsule
        create_resp = await auth_client.post(
            "/api/v1/capsules",
            json={
                "title": "Friends to Private",
                "latitude": 31.2844,
                "longitude": 121.2147,
                "visibility": "friends",
            },
        )
        assert create_resp.status_code == 201
        capsule_id = create_resp.json()["id"]

        # Update to private
        update_resp = await auth_client.patch(
            f"/api/v1/capsules/{capsule_id}",
            json={"visibility": "private"},
        )
        assert update_resp.status_code == 200
        assert update_resp.json()["visibility"] == "private"

    @pytest.mark.asyncio
    async def test_update_visibility_non_owner_returns_403(
        self, auth_client: AsyncClient, second_auth_client: AsyncClient
    ):
        """Non-owner cannot update visibility. Per T-07-10."""
        # Create capsule with first user
        create_resp = await auth_client.post(
            "/api/v1/capsules",
            json={
                "title": "Owner Only",
                "latitude": 31.2844,
                "longitude": 121.2147,
                "visibility": "public",
            },
        )
        capsule_id = create_resp.json()["id"]

        # Second user tries to update visibility
        update_resp = await second_auth_client.patch(
            f"/api/v1/capsules/{capsule_id}",
            json={"visibility": "private"},
        )
        assert update_resp.status_code == 403
        assert update_resp.json()["detail"]["code"] == "NOT_OWNER"

    @pytest.mark.asyncio
    async def test_update_visibility_after_unlock_blocked(
        self, auth_client: AsyncClient
    ):
        """Cannot update visibility after capsule is unlocked. Per D-19."""
        from sqlalchemy import text

        from app.database import engine
        from app.models.capsule import CapsuleStatus

        # Create capsule
        create_resp = await auth_client.post(
            "/api/v1/capsules",
            json={
                "title": "Unlocked Capsule",
                "latitude": 31.2844,
                "longitude": 121.2147,
                "visibility": "public",
            },
        )
        capsule_id = create_resp.json()["id"]

        # Set status to unlocked
        async with engine.begin() as conn:
            await conn.execute(
                text("UPDATE capsules SET status = :status WHERE id = :id"),
                {"status": CapsuleStatus.unlocked.value, "id": capsule_id},
            )

        # Try to update visibility
        update_resp = await auth_client.patch(
            f"/api/v1/capsules/{capsule_id}",
            json={"visibility": "private"},
        )
        assert update_resp.status_code == 403
        assert update_resp.json()["detail"]["code"] == "CAPSULE_UNLOCKED"