"""Tests for role-based access control (RBAC)."""

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.database import engine
from app.models.user import User, UserRole
from sqlalchemy.ext.asyncio import AsyncSession


class TestRBAC:
    """Tests for role-based access control."""

    @pytest.mark.asyncio
    async def test_admin_can_access_admin_endpoint(self, admin_client: AsyncClient) -> None:
        """Test admin user can access admin-only endpoint."""
        response = await admin_client.get("/api/v1/users/admin/list")
        assert response.status_code == 200

        data = response.json()
        assert "users" in data
        assert isinstance(data["users"], list)

    @pytest.mark.asyncio
    async def test_regular_user_forbidden_from_admin(
        self,
        auth_client: AsyncClient,
    ) -> None:
        """Test regular user cannot access admin endpoint."""
        response = await auth_client.get("/api/v1/users/admin/list")
        assert response.status_code == 403

        data = response.json()
        assert "Requires" in data["detail"]

    @pytest.mark.asyncio
    async def test_unauthenticated_forbidden_from_admin(
        self,
        client: AsyncClient,
    ) -> None:
        """Test unauthenticated user cannot access admin endpoint."""
        response = await client.get("/api/v1/users/admin/list")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_require_role_factory_produces_dependency(self) -> None:
        """Test require_role factory returns a callable dependency."""
        from app.api.deps.auth import require_role

        dep = require_role(UserRole.admin)
        assert callable(dep)

    @pytest.mark.asyncio
    async def test_admin_role_passes_all_checks(self, admin_client: AsyncClient) -> None:
        """Test admin user can access all endpoints (admin bypasses role checks)."""
        # Admin should be able to access regular user endpoints
        response = await admin_client.get("/api/v1/users/me")
        assert response.status_code == 200

        # Admin should be able to access admin endpoints
        response = await admin_client.get("/api/v1/users/admin/list")
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_admin_can_view_all_users(self, admin_client: AsyncClient) -> None:
        """Test admin endpoint returns all users in system."""
        response = await admin_client.get("/api/v1/users/admin/list")
        assert response.status_code == 200

        data = response.json()
        users = data["users"]
        assert isinstance(users, list)
        assert len(users) >= 1  # At least the admin user

        # Verify user structure
        for user in users:
            assert "id" in user
            assert "email" in user
            assert "role" in user
