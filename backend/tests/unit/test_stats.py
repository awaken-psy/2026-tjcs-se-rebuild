"""
Phase 3 Plan 03: Capsule Statistics - Test Suite
Tests for CapsuleView model, statistics schemas, debounce logic, and API endpoints.
Per MNG-03, D-20, D-21, D-22.
"""
import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.capsule import CapsuleStatus


# --- Task 1: CapsuleView model tests ---


def test_capsule_view_model_has_columns():
    """CapsuleView model has user_id, capsule_id, viewed_at columns."""
    from app.models.capsule_view import CapsuleView
    col_names = [c.name for c in CapsuleView.__table__.columns]
    assert "id" in col_names
    assert "user_id" in col_names
    assert "capsule_id" in col_names
    assert "viewed_at" in col_names


def test_capsule_view_has_unique_constraint():
    """CapsuleView has unique constraint on (user_id, capsule_id) for upsert pattern."""
    from app.models.capsule_view import CapsuleView
    constraint_names = [
        c.name for c in CapsuleView.__table__.constraints
        if hasattr(c, 'name')
    ]
    assert "uq_capsule_view_user_capsule" in constraint_names


def test_capsule_view_has_foreign_key_to_capsules():
    """CapsuleView has foreign key to capsules.id."""
    from app.models.capsule_view import CapsuleView
    fk_targets = []
    for c in CapsuleView.__table__.columns:
        for fk in c.foreign_keys:
            fk_targets.append(fk.target_fullname)
    assert "capsules.id" in fk_targets


def test_capsule_view_has_foreign_key_to_users():
    """CapsuleView has foreign key to users.id."""
    from app.models.capsule_view import CapsuleView
    fk_targets = []
    for c in CapsuleView.__table__.columns:
        for fk in c.foreign_keys:
            fk_targets.append(fk.target_fullname)
    assert "users.id" in fk_targets


def test_capsule_view_tablename():
    """CapsuleView has correct table name."""
    from app.models.capsule_view import CapsuleView
    assert CapsuleView.__tablename__ == "capsule_views"


# --- Task 2: Statistics schemas and service ---


def test_capsule_stats_schema():
    """CapsuleStats schema includes capsule_id, title, views_count, likes_count, unlocks_count."""
    from app.schemas.stats import CapsuleStats
    stats = CapsuleStats(capsule_id=1, title="Test", views_count=5, likes_count=3, unlocks_count=2)
    assert stats.capsule_id == 1
    assert stats.title == "Test"
    assert stats.views_count == 5
    assert stats.likes_count == 3
    assert stats.unlocks_count == 2
    assert stats.last_viewed_at is None


def test_capsule_stats_response_schema():
    """CapsuleStatsResponse includes items and total_capsules."""
    from app.schemas.stats import CapsuleStats, CapsuleStatsResponse
    stats = CapsuleStats(capsule_id=1, title="Test")
    resp = CapsuleStatsResponse(items=[stats], total_capsules=1)
    assert resp.total_capsules == 1
    assert len(resp.items) == 1
    assert resp.items[0].capsule_id == 1
    assert resp.items[0].title == "Test"


def test_stats_service_imports():
    """Stats service exports expected functions."""
    from app.services.stats import (
        record_view,
        get_capsule_stats,
        get_user_capsules_stats,
        increment_likes,
        increment_unlocks,
    )
    assert callable(record_view)
    assert callable(get_capsule_stats)
    assert callable(get_user_capsules_stats)
    assert callable(increment_likes)
    assert callable(increment_unlocks)


def test_debounce_window_defined():
    """Stats service defines DEBOUNCE_WINDOW as 1 minute per D-22."""
    from app.services.stats import DEBOUNCE_WINDOW
    from datetime import timedelta
    assert DEBOUNCE_WINDOW == timedelta(minutes=1)


# --- Task 3: API endpoint integration tests (require PostgreSQL) ---


@pytest.mark.asyncio
async def test_stats_for_owned_capsules(auth_client: AsyncClient):
    """Test viewing statistics for all owned capsules. Per MNG-03."""
    # Create multiple capsules
    await auth_client.post(
        "/api/v1/capsules",
        json={"title": "Stats Test 1", "latitude": 0, "longitude": 0},
    )
    await auth_client.post(
        "/api/v1/capsules",
        json={"title": "Stats Test 2", "latitude": 0, "longitude": 0},
    )

    stats_resp = await auth_client.get("/api/v1/capsules/stats")
    assert stats_resp.status_code == 200
    data = stats_resp.json()
    assert data["total_capsules"] >= 2
    assert len(data["items"]) >= 2
    # Check first capsule stats
    assert data["items"][0]["views_count"] == 0
    assert data["items"][0]["likes_count"] == 0
    assert data["items"][0]["unlocks_count"] == 0


@pytest.mark.asyncio
async def test_stats_for_empty_user(auth_client: AsyncClient):
    """Test viewing statistics for user with no capsules."""
    # Create new user with no capsules
    await auth_client.post(
        "/api/v1/auth/register/email",
        json={"email": "newuser@example.com", "password": "pass123"},
    )

    stats_resp = await auth_client.get("/api/v1/capsules/stats")
    assert stats_resp.status_code == 200
    data = stats_resp.json()
    assert data["total_capsules"] == 0
    assert len(data["items"]) == 0


@pytest.mark.asyncio
async def test_like_increments_immediately(auth_client: AsyncClient):
    """Test like count increments immediately. Per D-21."""
    create_resp = await auth_client.post(
        "/api/v1/capsules",
        json={"title": "Like Test", "latitude": 0, "longitude": 0},
    )
    capsule_id = create_resp.json()["id"]

    like_resp = await auth_client.post(f"/api/v1/capsules/{capsule_id}/like")
    assert like_resp.status_code == 200
    assert like_resp.json()["stats"]["likes_count"] == 1

    like_resp = await auth_client.post(f"/api/v1/capsules/{capsule_id}/like")
    assert like_resp.json()["stats"]["likes_count"] == 2


@pytest.mark.asyncio
async def test_like_not_found_returns_404(auth_client: AsyncClient):
    """Test like for non-existent capsule returns 404."""
    like_resp = await auth_client.post("/api/v1/capsules/99999/like")
    assert like_resp.status_code == 404


@pytest.mark.asyncio
async def test_view_count_debounce(auth_client: AsyncClient, client: AsyncClient):
    """Test view count uses 1-minute debounce. Per D-20, D-22."""
    create_resp = await auth_client.post(
        "/api/v1/capsules",
        json={
            "title": "Public Test",
            "latitude": 0,
            "longitude": 0,
            "visibility": "public",
            "unlock_type": "none",
        },
    )
    capsule_id = create_resp.json()["id"]

    # Register second user (viewer)
    await client.post(
        "/api/v1/auth/register/email",
        json={"email": "viewer@example.com", "password": "pass123"},
    )

    # First view - should increment
    await client.get(f"/api/v1/capsules/{capsule_id}")

    # Get stats for all capsules and find our capsule
    stats_resp = await auth_client.get("/api/v1/capsules/stats")
    stats_data = stats_resp.json()
    capsule_stats = next(
        (item for item in stats_data["items"] if item["capsule_id"] == capsule_id),
        None
    )
    assert capsule_stats is not None
    assert capsule_stats["views_count"] == 1

    # Second view within 1 minute - should NOT increment (debounced)
    await client.get(f"/api/v1/capsules/{capsule_id}")

    stats_resp = await auth_client.get("/api/v1/capsules/stats")
    stats_data = stats_resp.json()
    capsule_stats = next(
        (item for item in stats_data["items"] if item["capsule_id"] == capsule_id),
        None
    )
    assert capsule_stats is not None
    assert capsule_stats["views_count"] == 1  # Still 1, debounced
