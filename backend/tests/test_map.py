"""Test map API endpoints for spatial capsule discovery."""
import json

import pytest
from geoalchemy2 import WKTElement
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import engine
from app.models.capsule import Capsule, CapsuleStatus, UnlockType, Visibility
from app.models.friendship import Friendship, FriendshipStatus
from app.models.user import User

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
                "sw_lat": 31.27,
                "sw_lng": 121.20,
                "ne_lat": 31.30,
                "ne_lng": 121.23,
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
                "sw_lat": 31.27,
                "sw_lng": 121.20,
                "ne_lat": 31.30,
                "ne_lng": 121.23,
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
                "sw_lat": 31.27,
                "sw_lng": 121.20,
                "ne_lat": 31.30,
                "ne_lng": 121.23,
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
                "sw_lat": 31.28,
                "sw_lng": 121.21,
                "ne_lat": 31.30,
                "ne_lng": 121.23,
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


class TestFriendsVisibility:
    """Test friends-only visibility filtering on map (FRND-01, FRND-02)."""

    async def test_friends_visibility_public_only_for_non_friend(
        self, auth_client: AsyncClient, second_auth_client: AsyncClient
    ):
        """Non-friend user cannot see friends-only capsules on map. Per FRND-01."""
        # Get user IDs
        resp1 = await auth_client.get("/api/v1/users/me")
        user1_id = resp1.json()["id"]

        # Create friends-only capsule with user1
        async with AsyncSession(engine) as db:
            capsule = Capsule(
                title="Friends Only Capsule",
                content="Secret content for friends",
                location=WKTElement("POINT(121.2147 31.2844)", srid=4326),  # Tongji University Jiading Campus
                visibility=Visibility.friends,
                status=CapsuleStatus.published,
                unlock_type=UnlockType.none,
                creator_id=user1_id,
            )
            db.add(capsule)
            await db.commit()

        # Query map with user2 (second_auth_client) - should NOT see friends-only capsule
        response = await second_auth_client.get(
            "/api/v1/map/capsules",
            params={
                "sw_lat": 31.27,
                "sw_lng": 121.20,
                "ne_lat": 31.30,
                "ne_lng": 121.23,
                "zoom": 14,
            },
        )
        assert response.status_code == 200
        data = response.json()
        # Friends-only capsule should not be visible to non-friend
        assert not any(c["title"] == "Friends Only Capsule" for c in data["capsules"])

    async def test_friends_visibility_shows_friends_capsule(
        self, auth_client: AsyncClient, second_auth_client: AsyncClient
    ):
        """Friend user can see friends-only capsules on map. Per FRND-02."""
        # Get user IDs
        resp1 = await auth_client.get("/api/v1/users/me")
        user1_id = resp1.json()["id"]
        resp2 = await second_auth_client.get("/api/v1/users/me")
        user2_id = resp2.json()["id"]

        # Create accepted friendship (user1 -> user2)
        async with AsyncSession(engine) as db:
            friendship = Friendship(
                requester_id=user1_id,
                accepter_id=user2_id,
                status=FriendshipStatus.accepted,
            )
            db.add(friendship)

            # Create friends-only capsule with user1
            capsule = Capsule(
                title="Friends Only Capsule",
                content="Secret content for friends",
                location=WKTElement("POINT(121.2147 31.2844)", srid=4326),  # Tongji University Jiading Campus
                visibility=Visibility.friends,
                status=CapsuleStatus.published,
                unlock_type=UnlockType.none,
                creator_id=user1_id,
            )
            db.add(capsule)
            await db.commit()

        # Query map with user2 - should see friends-only capsule
        response = await second_auth_client.get(
            "/api/v1/map/capsules",
            params={
                "sw_lat": 31.27,
                "sw_lng": 121.20,
                "ne_lat": 31.30,
                "ne_lng": 121.23,
                "zoom": 14,
            },
        )
        assert response.status_code == 200
        data = response.json()
        # Friends-only capsule should be visible to friend
        assert any(c["title"] == "Friends Only Capsule" for c in data["capsules"])

    async def test_friends_capsule_excluded_after_friendship_ends(
        self, auth_client: AsyncClient, second_auth_client: AsyncClient
    ):
        """Friends-only capsule becomes invisible when friendship ends. Per FRND-01."""
        # Get user IDs
        resp1 = await auth_client.get("/api/v1/users/me")
        user1_id = resp1.json()["id"]
        resp2 = await second_auth_client.get("/api/v1/users/me")
        user2_id = resp2.json()["id"]

        # Create rejected friendship (simulating ended friendship)
        async with AsyncSession(engine) as db:
            friendship = Friendship(
                requester_id=user1_id,
                accepter_id=user2_id,
                status=FriendshipStatus.rejected,
            )
            db.add(friendship)

            # Create friends-only capsule with user1
            capsule = Capsule(
                title="Friends Only Capsule Rejected",
                content="Secret content",
                location=WKTElement("POINT(121.2147 31.2844)", srid=4326),  # Tongji University Jiading Campus
                visibility=Visibility.friends,
                status=CapsuleStatus.published,
                unlock_type=UnlockType.none,
                creator_id=user1_id,
            )
            db.add(capsule)
            await db.commit()

        # Query map with user2 - should NOT see friends-only capsule
        response = await second_auth_client.get(
            "/api/v1/map/capsules",
            params={
                "sw_lat": 31.27,
                "sw_lng": 121.20,
                "ne_lat": 31.30,
                "ne_lng": 121.23,
                "zoom": 14,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert not any(
            c["title"] == "Friends Only Capsule Rejected" for c in data["capsules"]
        )

    async def test_friends_capsule_requires_unlock_status(
        self, auth_client: AsyncClient, second_auth_client: AsyncClient
    ):
        """Friends capsules still need unlock conditions (status check). Per D-25."""
        # Get user IDs
        resp1 = await auth_client.get("/api/v1/users/me")
        user1_id = resp1.json()["id"]
        resp2 = await second_auth_client.get("/api/v1/users/me")
        user2_id = resp2.json()["id"]

        # Create accepted friendship
        async with AsyncSession(engine) as db:
            friendship = Friendship(
                requester_id=user1_id,
                accepter_id=user2_id,
                status=FriendshipStatus.accepted,
            )
            db.add(friendship)

            # Create friends-only capsule with DRAFT status (not published)
            capsule = Capsule(
                title="Draft Friends Capsule",
                content="Draft content",
                location=WKTElement("POINT(121.2147 31.2844)", srid=4326),  # Tongji University Jiading Campus
                visibility=Visibility.friends,
                status=CapsuleStatus.draft,
                unlock_type=UnlockType.none,
                creator_id=user1_id,
            )
            db.add(capsule)
            await db.commit()

        # Query map with user2 - should NOT see draft friends capsule
        response = await second_auth_client.get(
            "/api/v1/map/capsules",
            params={
                "sw_lat": 31.27,
                "sw_lng": 121.20,
                "ne_lat": 31.30,
                "ne_lng": 121.23,
                "zoom": 14,
            },
        )
        assert response.status_code == 200
        data = response.json()
        # Draft capsule should not appear regardless of visibility
        assert not any(c["title"] == "Draft Friends Capsule" for c in data["capsules"])

    async def test_map_capsule_item_includes_visibility_field(
        self, auth_client: AsyncClient
    ):
        """MapCapsuleItem includes visibility field for frontend rendering. Per D-22."""
        # Get user ID
        resp = await auth_client.get("/api/v1/users/me")
        user_id = resp.json()["id"]

        # Create public capsule
        async with AsyncSession(engine) as db:
            capsule = Capsule(
                title="Public Capsule",
                content="Public content",
                location=WKTElement("POINT(121.2147 31.2844)", srid=4326),  # Tongji University Jiading Campus
                visibility=Visibility.public,
                status=CapsuleStatus.published,
                unlock_type=UnlockType.none,
                creator_id=user_id,
            )
            db.add(capsule)
            await db.commit()

        # Query map
        response = await auth_client.get(
            "/api/v1/map/capsules",
            params={
                "sw_lat": 31.27,
                "sw_lng": 121.20,
                "ne_lat": 31.30,
                "ne_lng": 121.23,
                "zoom": 14,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["capsules"]) >= 1
        # Check visibility field is present
        for capsule in data["capsules"]:
            assert "visibility" in capsule

    async def test_owner_can_see_own_friends_capsule(
        self, auth_client: AsyncClient
    ):
        """Owner can see their own friends-only capsules on map."""
        # Get user ID
        resp = await auth_client.get("/api/v1/users/me")
        user_id = resp.json()["id"]

        # Create friends-only capsule
        async with AsyncSession(engine) as db:
            capsule = Capsule(
                title="My Friends Capsule",
                content="My content",
                location=WKTElement("POINT(121.2147 31.2844)", srid=4326),  # Tongji University Jiading Campus
                visibility=Visibility.friends,
                status=CapsuleStatus.published,
                unlock_type=UnlockType.none,
                creator_id=user_id,
            )
            db.add(capsule)
            await db.commit()

        # Query map with owner
        response = await auth_client.get(
            "/api/v1/map/capsules",
            params={
                "sw_lat": 31.27,
                "sw_lng": 121.20,
                "ne_lat": 31.30,
                "ne_lng": 121.23,
                "zoom": 14,
            },
        )
        assert response.status_code == 200
        data = response.json()
        # Owner should see their own friends-only capsule
        assert any(c["title"] == "My Friends Capsule" for c in data["capsules"])
