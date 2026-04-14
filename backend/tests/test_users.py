"""Tests for user profile and public profile endpoints."""

import pytest
from httpx import AsyncClient


class TestUserProfile:
    """Tests for viewing and editing own profile."""

    @pytest.mark.asyncio
    async def test_get_own_profile(self, auth_client: AsyncClient) -> None:
        """Test GET /users/me returns full private profile."""
        response = await auth_client.get("/api/v1/users/me")
        assert response.status_code == 200

        data = response.json()
        assert "email" in data
        assert "phone" in data
        assert "bio" in data
        assert "role" in data
        assert "is_active" in data

    @pytest.mark.asyncio
    async def test_update_display_name(self, auth_client: AsyncClient) -> None:
        """Test PUT /users/me updates display_name."""
        response = await auth_client.put(
            "/api/v1/users/me",
            json={"display_name": "New Name"},
        )
        assert response.status_code == 200

        data = response.json()
        assert data["display_name"] == "New Name"

    @pytest.mark.asyncio
    async def test_update_bio(self, auth_client: AsyncClient) -> None:
        """Test PUT /users/me updates bio."""
        response = await auth_client.put(
            "/api/v1/users/me",
            json={"bio": "Hello world"},
        )
        assert response.status_code == 200

        data = response.json()
        assert data["bio"] == "Hello world"

    @pytest.mark.asyncio
    async def test_update_both_fields(self, auth_client: AsyncClient) -> None:
        """Test PUT /users/me updates both display_name and bio."""
        response = await auth_client.put(
            "/api/v1/users/me",
            json={"display_name": "Updated Name", "bio": "Updated bio"},
        )
        assert response.status_code == 200

        data = response.json()
        assert data["display_name"] == "Updated Name"
        assert data["bio"] == "Updated bio"

    @pytest.mark.asyncio
    async def test_update_display_name_too_long(self, auth_client: AsyncClient) -> None:
        """Test PUT /users/me rejects display_name > 100 chars."""
        long_name = "a" * 101
        response = await auth_client.put(
            "/api/v1/users/me",
            json={"display_name": long_name},
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_update_bio_too_long(self, auth_client: AsyncClient) -> None:
        """Test PUT /users/me rejects bio > 500 chars."""
        long_bio = "b" * 501
        response = await auth_client.put(
            "/api/v1/users/me",
            json={"bio": long_bio},
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_get_own_stats(self, auth_client: AsyncClient) -> None:
        """Test GET /users/me/stats returns capsule statistics."""
        response = await auth_client.get("/api/v1/users/me/stats")
        assert response.status_code == 200

        data = response.json()
        assert "capsules_created" in data
        assert "capsules_unlocked" in data
        assert "capsules_collected" in data
        assert data["capsules_created"] == 0
        assert data["capsules_unlocked"] == 0
        assert data["capsules_collected"] == 0

    @pytest.mark.asyncio
    async def test_unauthenticated_access(self, client: AsyncClient) -> None:
        """Test GET /users/me without auth cookies returns 401."""
        response = await client.get("/api/v1/users/me")
        assert response.status_code == 401


class TestPublicProfile:
    """Tests for viewing other users' public profiles."""

    @pytest.mark.asyncio
    async def test_get_public_profile(
        self,
        client: AsyncClient,
        test_user_data: dict,
    ) -> None:
        """Test GET /users/{user_id} returns public profile for other user."""
        # Register user A
        response_a = await client.post(
            "/api/v1/auth/register/email", json=test_user_data
        )
        user_a_data = response_a.json()
        user_a_id = user_a_data["id"]

        # Register user B with different email
        user_b_data = test_user_data.copy()
        user_b_data["email"] = "userb@example.com"
        user_b_data["display_name"] = "User B"
        response_b = await client.post("/api/v1/auth/register/email", json=user_b_data)

        # Get user A's profile as user B
        response = await client.get(f"/api/v1/users/{user_a_id}")
        assert response.status_code == 200

        data = response.json()
        assert data["id"] == user_a_id
        assert data["display_name"] == test_user_data["display_name"]
        # Public profile should NOT contain sensitive fields
        assert "email" not in data
        assert "phone" not in data
        assert "password_hash" not in data
        assert "is_active" not in data
        assert "role" not in data

    @pytest.mark.asyncio
    async def test_public_profile_excludes_sensitive(
        self,
        client: AsyncClient,
        test_user_data: dict,
    ) -> None:
        """Test public profile excludes email, phone, and other sensitive fields."""
        response = await client.post("/api/v1/auth/register/email", json=test_user_data)
        user_data = response.json()
        user_id = user_data["id"]

        response = await client.get(f"/api/v1/users/{user_id}")
        assert response.status_code == 200

        data = response.json()
        sensitive_fields = [
            "email",
            "phone",
            "password_hash",
            "is_active",
            "role",
            "bio",
        ]
        for field in sensitive_fields:
            assert (
                field not in data
            ), f"Sensitive field {field} should not be in public profile"

        # Public fields should be present
        assert "id" in data
        assert "display_name" in data
        assert "avatar_url" in data
        assert "capsules_created" in data
        assert "capsules_unlocked" in data
        assert "capsules_collected" in data

    @pytest.mark.asyncio
    async def test_get_nonexistent_user(self, auth_client: AsyncClient) -> None:
        """Test GET /users/99999 returns 404 (authenticated)."""
        response = await auth_client.get("/api/v1/users/99999")
        assert response.status_code == 404

        data = response.json()
        assert data["detail"]["code"] == "USER_NOT_FOUND"

    @pytest.mark.asyncio
    async def test_public_profile_requires_auth(self, client: AsyncClient) -> None:
        """Test GET /users/{id} requires authentication."""
        # Create a user first
        test_data = {
            "email": "test@example.com",
            "password": "testPass123",
            "display_name": "Test User",
        }
        response = await client.post("/api/v1/auth/register/email", json=test_data)
        user_id = response.json()["id"]

        # Clear cookies by creating a new client
        from httpx import ASGITransport
        from httpx import AsyncClient as NewAsyncClient

        from app.main import app

        transport = ASGITransport(app=app)
        unauth_client = NewAsyncClient(transport=transport, base_url="http://test")

        response = await unauth_client.get(f"/api/v1/users/{user_id}")
        assert response.status_code == 401


class TestUserSearch:
    """Tests for user search endpoint (D-13)."""

    @pytest.mark.asyncio
    async def test_search_users_by_display_name(
        self,
        client: AsyncClient,
        test_user_data: dict,
    ) -> None:
        """Test GET /users/search returns users matching display_name."""
        # Register user A with specific display_name
        user_a_data = test_user_data.copy()
        user_a_data["display_name"] = "Alice Test"
        response_a = await client.post("/api/v1/auth/register/email", json=user_a_data)
        assert response_a.status_code == 200

        # Register user B with different display_name
        user_b_data = test_user_data.copy()
        user_b_data["email"] = "bob@example.com"
        user_b_data["display_name"] = "Bob Smith"
        response_b = await client.post("/api/v1/auth/register/email", json=user_b_data)
        assert response_b.status_code == 200

        # Register user C with "Test" in display_name
        user_c_data = test_user_data.copy()
        user_c_data["email"] = "charlie@example.com"
        user_c_data["display_name"] = "Charlie TestUser"
        response_c = await client.post("/api/v1/auth/register/email", json=user_c_data)
        assert response_c.status_code == 200
        user_c_id = response_c.json()["id"]

        # Search for "Test" as user C - should find Alice Test
        response = await client.get("/api/v1/users/search", params={"query": "Test"})
        assert response.status_code == 200

        data = response.json()
        assert "items" in data
        assert "total" in data
        assert data["total"] >= 1  # At least Alice Test

        # Verify current user (Charlie TestUser) is excluded from results
        result_ids = [u["id"] for u in data["items"]]
        assert user_c_id not in result_ids

    @pytest.mark.asyncio
    async def test_search_users_requires_query(self, auth_client: AsyncClient) -> None:
        """Test GET /users/search without query returns 422."""
        response = await auth_client.get("/api/v1/users/search")
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_search_users_empty_query(self, auth_client: AsyncClient) -> None:
        """Test GET /users/search with empty query returns empty list."""
        response = await auth_client.get(
            "/api/v1/users/search", params={"query": "NonexistentUser12345"}
        )
        assert response.status_code == 200

        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0

    @pytest.mark.asyncio
    async def test_search_users_excludes_self(
        self,
        client: AsyncClient,
        test_user_data: dict,
    ) -> None:
        """Test search excludes current user from results."""
        # Register user with unique display_name
        user_data = test_user_data.copy()
        user_data["display_name"] = "UniqueDisplayName123"
        response = await client.post("/api/v1/auth/register/email", json=user_data)
        assert response.status_code == 200
        user_id = response.json()["id"]

        # Search for own display_name
        response = await client.get(
            "/api/v1/users/search", params={"query": "UniqueDisplayName123"}
        )
        assert response.status_code == 200

        data = response.json()
        # Should not find self
        result_ids = [u["id"] for u in data["items"]]
        assert user_id not in result_ids

    @pytest.mark.asyncio
    async def test_search_users_pagination(
        self,
        client: AsyncClient,
        test_user_data: dict,
    ) -> None:
        """Test pagination works correctly."""
        # Register multiple users with "testuser_pagination" in display_name
        for i in range(5):
            user_data = test_user_data.copy()
            user_data["email"] = f"pagination{i}@example.com"
            user_data["display_name"] = f"testuser_pagination_{i}"
            await client.post("/api/v1/auth/register/email", json=user_data)

        # Create a searcher user
        searcher_data = test_user_data.copy()
        searcher_data["email"] = "searcher@example.com"
        searcher_data["display_name"] = "Searcher"
        await client.post("/api/v1/auth/register/email", json=searcher_data)

        # Search with page=1, page_size=2
        response = await client.get(
            "/api/v1/users/search",
            params={"query": "testuser_pagination", "page": 1, "page_size": 2},
        )
        assert response.status_code == 200

        data = response.json()
        assert len(data["items"]) == 2
        assert data["page"] == 1
        assert data["page_size"] == 2
        assert data["total"] == 5

        # Get page 2
        response2 = await client.get(
            "/api/v1/users/search",
            params={"query": "testuser_pagination", "page": 2, "page_size": 2},
        )
        assert response2.status_code == 200

        data2 = response2.json()
        assert len(data2["items"]) == 2
        assert data2["page"] == 2

        # Get page 3
        response3 = await client.get(
            "/api/v1/users/search",
            params={"query": "testuser_pagination", "page": 3, "page_size": 2},
        )
        assert response3.status_code == 200

        data3 = response3.json()
        assert len(data3["items"]) == 1  # Only 1 remaining
        assert data3["page"] == 3

    @pytest.mark.asyncio
    async def test_search_users_case_insensitive(
        self,
        client: AsyncClient,
        test_user_data: dict,
    ) -> None:
        """Test search is case-insensitive."""
        # Register user with specific display_name
        user_data = test_user_data.copy()
        user_data["email"] = "cased@example.com"
        user_data["display_name"] = "TestCaseUser"
        await client.post("/api/v1/auth/register/email", json=user_data)

        # Create a searcher
        searcher_data = test_user_data.copy()
        searcher_data["email"] = "searcher2@example.com"
        searcher_data["display_name"] = "Searcher2"
        await client.post("/api/v1/auth/register/email", json=searcher_data)

        # Search with different cases
        for query in ["testcaseuser", "TESTCASEUSER", "TeStCaSeUsEr"]:
            response = await client.get("/api/v1/users/search", params={"query": query})
            assert response.status_code == 200
            data = response.json()
            assert data["total"] >= 1, f"Should find user with query: {query}"

    @pytest.mark.asyncio
    async def test_search_users_requires_auth(self, client: AsyncClient) -> None:
        """Test GET /users/search requires authentication."""
        # Create a new unauthenticated client
        from httpx import ASGITransport
        from httpx import AsyncClient as NewAsyncClient

        from app.main import app

        transport = ASGITransport(app=app)
        unauth_client = NewAsyncClient(transport=transport, base_url="http://test")

        response = await unauth_client.get(
            "/api/v1/users/search", params={"query": "test"}
        )
        assert response.status_code == 401
