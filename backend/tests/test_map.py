"""Test map API endpoints for spatial capsule discovery."""
import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


class TestMapCapsulesBbox:
    """Test GET /map/capsules bounding box query."""

    async def test_map_capsules_bbox_empty(self, auth_client: AsyncClient):
        """Empty bbox with no capsules returns empty list."""
        response = await auth_client.get(
            "/api/v1/map/capsules",
            params={
                "sw_lat": 0.0,
                "sw_lng": 0.0,
                "ne_lat": 0.05,
                "ne_lng": 0.05,
                "zoom": 14,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["capsules"] == []
        assert data["total"] == 0

    async def test_map_capsules_bbox_with_capsules(
        self, auth_client: AsyncClient, capsule_in_bbox
    ):
        """Bbox containing capsules returns them."""
        response = await auth_client.get(
            "/api/v1/map/capsules",
            params={
                "sw_lat": 39.94,
                "sw_lng": 116.34,
                "ne_lat": 39.96,
                "ne_lng": 116.36,
                "zoom": 14,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["capsules"]) >= 1
        assert data["total"] >= 1

    async def test_map_capsules_bbox_large(self, auth_client: AsyncClient):
        """Bbox larger than 10km returns 400 error."""
        response = await auth_client.get(
            "/api/v1/map/capsules",
            params={
                "sw_lat": 30.0,
                "sw_lng": 100.0,
                "ne_lat": 31.0,
                "ne_lng": 101.0,
                "zoom": 5,
            },
        )
        assert response.status_code == 400

    async def test_map_capsules_bbox_requires_auth(self, client: AsyncClient):
        """Unauthenticated request returns 401."""
        response = await client.get(
            "/api/v1/map/capsules",
            params={
                "sw_lat": 39.94,
                "sw_lng": 116.34,
                "ne_lat": 39.96,
                "ne_lng": 116.36,
                "zoom": 14,
            },
        )
        assert response.status_code == 401


class TestMapCapsulesFilter:
    """Test GET /map/capsules filtering by tags and status."""

    async def test_map_capsules_filter_tags(
        self, auth_client: AsyncClient, capsule_with_tags
    ):
        """Filter by tags returns matching capsules."""
        response = await auth_client.get(
            "/api/v1/map/capsules",
            params={
                "sw_lat": 39.94,
                "sw_lng": 116.34,
                "ne_lat": 39.96,
                "ne_lng": 116.36,
                "zoom": 14,
                "tags": "graduation,memory",
            },
        )
        assert response.status_code == 200
        data = response.json()
        for cap in data["capsules"]:
            assert any(t in ["graduation", "memory"] for t in (cap["tags"] or []))

    async def test_map_capsules_filter_status(
        self, auth_client: AsyncClient, capsule_unlocked
    ):
        """Filter by status returns matching capsules."""
        response = await auth_client.get(
            "/api/v1/map/capsules",
            params={
                "sw_lat": 39.95,
                "sw_lng": 116.35,
                "ne_lat": 39.97,
                "ne_lng": 116.37,
                "zoom": 14,
                "status": "unlocked",
            },
        )
        assert response.status_code == 200
        data = response.json()
        for cap in data["capsules"]:
            assert cap["status"] == "unlocked"


class TestMapCapsuleSummary:
    """Test GET /map/capsules/{id}/summary endpoint."""

    async def test_map_capsule_summary_found(
        self, auth_client: AsyncClient, capsule_published
    ):
        """Valid capsule returns summary."""
        response = await auth_client.get(
            f"/api/v1/map/capsules/{capsule_published}/summary"
        )
        assert response.status_code == 200
        data = response.json()
        assert "title" in data
        assert "tags" in data
        assert "status" in data

    async def test_map_capsule_summary_not_found(self, auth_client: AsyncClient):
        """Non-existent capsule returns 404."""
        response = await auth_client.get("/api/v1/map/capsules/99999/summary")
        assert response.status_code == 404
