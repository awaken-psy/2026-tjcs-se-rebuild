"""
Phase 7: Social & Friends - Report API Tests
Tests SOCL-04 report endpoints.
"""
import pytest
from httpx import AsyncClient
from sqlalchemy import text

from app.database import engine
from app.models.capsule import Capsule, CapsuleStatus


@pytest.fixture
async def published_capsule_for_report(auth_client: AsyncClient) -> dict:
    """Create and publish a public capsule for report tests."""
    response = await auth_client.post(
        "/api/v1/capsules",
        json={
            "title": "Report Test Capsule",
            "content": "Content that might be reported",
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

    return {"id": capsule_id, "title": "Report Test Capsule"}


# --- D-05, D-06: Create report with preset reason ---


@pytest.mark.asyncio
async def test_create_report_with_preset_reason(
    auth_client: AsyncClient, published_capsule_for_report: dict
):
    """Report a capsule with preset reason returns 201."""
    response = await auth_client.post(
        "/api/v1/reports",
        json={
            "capsule_id": published_capsule_for_report["id"],
            "reason": "SPAM",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["capsule_id"] == published_capsule_for_report["id"]
    assert data["reason"] == "SPAM"
    assert data["status"] == "pending"
    assert "id" in data
    assert "created_at" in data


@pytest.mark.asyncio
async def test_create_report_with_other_reason_and_details(
    auth_client: AsyncClient, published_capsule_for_report: dict
):
    """Report with OTHER reason requires details and returns 201."""
    response = await auth_client.post(
        "/api/v1/reports",
        json={
            "capsule_id": published_capsule_for_report["id"],
            "reason": "OTHER",
            "details": "This is a custom report reason",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["reason"] == "OTHER"
    assert data["details"] == "This is a custom report reason"


@pytest.mark.asyncio
async def test_create_report_with_other_reason_without_details_returns_422(
    auth_client: AsyncClient, published_capsule_for_report: dict
):
    """Report with OTHER reason but no details returns 422."""
    response = await auth_client.post(
        "/api/v1/reports",
        json={
            "capsule_id": published_capsule_for_report["id"],
            "reason": "OTHER",
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_multiple_reports_same_user_same_capsule(
    auth_client: AsyncClient, published_capsule_for_report: dict
):
    """Per D-08: Same user can report same capsule multiple times."""
    # First report
    response1 = await auth_client.post(
        "/api/v1/reports",
        json={
            "capsule_id": published_capsule_for_report["id"],
            "reason": "SPAM",
        },
    )
    assert response1.status_code == 201

    # Second report (different reason)
    response2 = await auth_client.post(
        "/api/v1/reports",
        json={
            "capsule_id": published_capsule_for_report["id"],
            "reason": "INAPPROPRIATE",
        },
    )
    assert response2.status_code == 201
    assert response2.json()["id"] != response1.json()["id"]

    # Third report (with details)
    response3 = await auth_client.post(
        "/api/v1/reports",
        json={
            "capsule_id": published_capsule_for_report["id"],
            "reason": "OTHER",
            "details": "Additional concern",
        },
    )
    assert response3.status_code == 201


@pytest.mark.asyncio
async def test_create_report_invalid_reason_returns_422(
    auth_client: AsyncClient, published_capsule_for_report: dict
):
    """Invalid reason value returns 422."""
    response = await auth_client.post(
        "/api/v1/reports",
        json={
            "capsule_id": published_capsule_for_report["id"],
            "reason": "INVALID_REASON",
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_report_requires_auth(client: AsyncClient):
    """Creating report requires authentication."""
    # Create a capsule using direct DB insertion to avoid auth
    from geoalchemy2 import WKTElement
    from sqlalchemy.ext.asyncio import AsyncSession

    from app.database import engine

    async with AsyncSession(engine) as db:
        capsule = Capsule(
            title="Test Capsule",
            content="Content",
            location=WKTElement("POINT(121.2147 31.2844)", srid=4326),  # Tongji University Jiading Campus
            visibility="public",
            status=CapsuleStatus.published,
            unlock_type="none",
            creator_id=None,  # No creator
        )
        db.add(capsule)
        await db.commit()
        await db.refresh(capsule)
        capsule_id = capsule.id

    # Try to report without auth
    response = await client.post(
        "/api/v1/reports",
        json={
            "capsule_id": capsule_id,
            "reason": "SPAM",
        },
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_create_report_capsule_not_found_returns_404(auth_client: AsyncClient):
    """Reporting non-existent capsule returns 404."""
    response = await auth_client.post(
        "/api/v1/reports",
        json={
            "capsule_id": 99999,
            "reason": "SPAM",
        },
    )
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "CAPSULE_NOT_FOUND"


# --- D-07: List my reports ---


@pytest.mark.asyncio
async def test_list_my_reports(
    auth_client: AsyncClient, published_capsule_for_report: dict
):
    """Per D-07: User can view their own reports with status."""
    # Create some reports
    await auth_client.post(
        "/api/v1/reports",
        json={
            "capsule_id": published_capsule_for_report["id"],
            "reason": "SPAM",
        },
    )
    await auth_client.post(
        "/api/v1/reports",
        json={
            "capsule_id": published_capsule_for_report["id"],
            "reason": "INAPPROPRIATE",
        },
    )

    # List reports
    response = await auth_client.get("/api/v1/reports/my")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert "page" in data
    assert "page_size" in data
    assert data["total"] >= 2


@pytest.mark.asyncio
async def test_list_my_reports_includes_status(
    auth_client: AsyncClient, published_capsule_for_report: dict
):
    """Reports include status field (pending/reviewed/resolved)."""
    # Create a report
    await auth_client.post(
        "/api/v1/reports",
        json={
            "capsule_id": published_capsule_for_report["id"],
            "reason": "SPAM",
        },
    )

    # List reports
    response = await auth_client.get("/api/v1/reports/my")
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) >= 1
    assert data["items"][0]["status"] == "pending"


@pytest.mark.asyncio
async def test_list_my_reports_pagination(auth_client: AsyncClient):
    """List reports supports pagination."""
    response = await auth_client.get("/api/v1/reports/my?page=1&page_size=10")
    assert response.status_code == 200
    data = response.json()
    assert data["page"] == 1
    assert data["page_size"] == 10


@pytest.mark.asyncio
async def test_list_my_reports_only_own_reports(
    auth_client: AsyncClient, second_auth_client: AsyncClient
):
    """Only user's own reports are returned, not others'."""
    # Create a report with first user
    create_resp = await auth_client.post(
        "/api/v1/capsules",
        json={
            "title": "Other User Capsule",
            "content": "Content",
            "latitude": 31.2844,
            "longitude": 121.2147,
            "visibility": "public",
            "unlock_type": "none",
        },
    )
    assert create_resp.status_code == 201
    capsule_id = create_resp.json()["id"]
    await auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")

    # Second user reports it
    report_resp = await second_auth_client.post(
        "/api/v1/reports",
        json={"capsule_id": capsule_id, "reason": "SPAM"},
    )
    assert report_resp.status_code == 201
    second_user_report_id = report_resp.json()["id"]

    # First user lists their reports - should not see second user's report
    list_resp = await auth_client.get("/api/v1/reports/my")
    assert list_resp.status_code == 200
    data = list_resp.json()
    # First user didn't create any reports, so should be empty
    for item in data["items"]:
        assert item["id"] != second_user_report_id


@pytest.mark.asyncio
async def test_list_my_reports_requires_auth(client: AsyncClient):
    """Listing reports requires authentication."""
    response = await client.get("/api/v1/reports/my")
    assert response.status_code == 401


# --- All preset reasons work ---


@pytest.mark.asyncio
async def test_create_report_all_preset_reasons(
    auth_client: AsyncClient, published_capsule_for_report: dict
):
    """All preset reasons can be used to create reports."""
    preset_reasons = ["SPAM", "FALSE_INFO", "INAPPROPRIATE", "COPYRIGHT"]

    for reason in preset_reasons:
        response = await auth_client.post(
            "/api/v1/reports",
            json={
                "capsule_id": published_capsule_for_report["id"],
                "reason": reason,
            },
        )
        assert response.status_code == 201, f"Failed for reason: {reason}"
        assert response.json()["reason"] == reason
