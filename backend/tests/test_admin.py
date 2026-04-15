"""
Phase 8: Admin Dashboard - Admin API Tests
Tests for admin report processing endpoints.
"""
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.admin_log import AdminActionType, AdminLog
from app.models.capsule import Capsule
from app.models.report import Report, ReportStatus
from app.models.user import User


class TestAdminReportProcessing:
    """Tests for admin report processing functionality."""

    @pytest.mark.asyncio
    async def test_list_pending_reports(
        self, admin_client: AsyncClient, auth_client: AsyncClient
    ) -> None:
        """Test admin can list pending reports."""
        # Create a capsule and report it
        create_resp = await auth_client.post(
            "/api/v1/capsules",
            json={
                "title": "Reported Capsule",
                "content": "Content to report",
                "latitude": 31.2844,
                "longitude": 121.2147,
                "visibility": "public",
                "unlock_type": "none",
            },
        )
        assert create_resp.status_code == 201
        capsule_id = create_resp.json()["id"]
        await auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")

        # Create a report
        report_resp = await auth_client.post(
            "/api/v1/reports",
            json={"capsule_id": capsule_id, "reason": "SPAM"},
        )
        assert report_resp.status_code == 201
        report_id = report_resp.json()["id"]

        # List pending reports
        list_resp = await admin_client.get("/api/v1/admin/reports/pending")
        assert list_resp.status_code == 200
        data = list_resp.json()
        assert "items" in data
        assert "total" in data
        assert "page" in data
        assert "page_size" in data

        # Verify report is in the list
        report_ids = [item["id"] for item in data["items"]]
        assert report_id in report_ids

    @pytest.mark.asyncio
    async def test_dismiss_report(
        self, admin_client: AsyncClient, auth_client: AsyncClient
    ) -> None:
        """Test admin can dismiss a report (status becomes reviewed)."""
        # Create a capsule and report it
        create_resp = await auth_client.post(
            "/api/v1/capsules",
            json={
                "title": "Reported Capsule 2",
                "content": "Content to report",
                "latitude": 31.2844,
                "longitude": 121.2147,
                "visibility": "public",
                "unlock_type": "none",
            },
        )
        assert create_resp.status_code == 201
        capsule_id = create_resp.json()["id"]
        await auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")

        # Create a report
        report_resp = await auth_client.post(
            "/api/v1/reports",
            json={"capsule_id": capsule_id, "reason": "SPAM"},
        )
        assert report_resp.status_code == 201
        report_id = report_resp.json()["id"]

        # Dismiss the report
        dismiss_resp = await admin_client.post(
            f"/api/v1/admin/reports/{report_id}/process",
            json={"action": "dismiss"},
        )
        assert dismiss_resp.status_code == 200

        # Verify report status is reviewed
        list_resp = await admin_client.get("/api/v1/admin/reports/pending")
        data = list_resp.json()
        report_ids = [item["id"] for item in data["items"]]
        assert report_id not in report_ids

    @pytest.mark.asyncio
    async def test_confirm_report_delete_capsule(
        self, admin_client: AsyncClient, auth_client: AsyncClient
    ) -> None:
        """Test admin can confirm report with delete capsule action."""
        # Create a capsule and report it
        create_resp = await auth_client.post(
            "/api/v1/capsules",
            json={
                "title": "Capsule to Delete",
                "content": "Content to report",
                "latitude": 31.2844,
                "longitude": 121.2147,
                "visibility": "public",
                "unlock_type": "none",
            },
        )
        assert create_resp.status_code == 201
        capsule_id = create_resp.json()["id"]
        await auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")

        # Create a report
        report_resp = await auth_client.post(
            "/api/v1/reports",
            json={"capsule_id": capsule_id, "reason": "INAPPROPRIATE"},
        )
        assert report_resp.status_code == 201
        report_id = report_resp.json()["id"]

        # Confirm report with delete capsule action
        confirm_resp = await admin_client.post(
            f"/api/v1/admin/reports/{report_id}/process",
            json={
                "action": "confirm",
                "delete_capsule": True,
            },
        )
        assert confirm_resp.status_code == 200

        # Verify capsule is soft-deleted
        from app.database import engine

        async with AsyncSession(engine) as db:
            result = await db.execute(select(Capsule).where(Capsule.id == capsule_id))
            capsule = result.scalar_one_or_none()
            assert capsule is not None
            assert capsule.is_deleted is True

    @pytest.mark.asyncio
    async def test_confirm_report_ban_user(
        self, admin_client: AsyncClient, auth_client: AsyncClient
    ) -> None:
        """Test admin can confirm report with ban user action."""
        # Create a capsule and report it
        create_resp = await auth_client.post(
            "/api/v1/capsules",
            json={
                "title": "Bannable Content",
                "content": "Content to report",
                "latitude": 31.2844,
                "longitude": 121.2147,
                "visibility": "public",
                "unlock_type": "none",
            },
        )
        assert create_resp.status_code == 201
        capsule_id = create_resp.json()["id"]
        await auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")

        # Create a report
        report_resp = await auth_client.post(
            "/api/v1/reports",
            json={"capsule_id": capsule_id, "reason": "SPAM"},
        )
        assert report_resp.status_code == 201
        report_id = report_resp.json()["id"]

        # Confirm report with ban user action
        confirm_resp = await admin_client.post(
            f"/api/v1/admin/reports/{report_id}/process",
            json={
                "action": "confirm",
                "ban_creator": True,
            },
        )
        assert confirm_resp.status_code == 200

        # Verify user is banned
        from app.database import engine

        async with AsyncSession(engine) as db:
            # Get the creator of the capsule
            result = await db.execute(select(Capsule).where(Capsule.id == capsule_id))
            capsule = result.scalar_one_or_none()
            assert capsule is not None

            user_result = await db.execute(select(User).where(User.id == capsule.creator_id))
            user = user_result.scalar_one_or_none()
            assert user is not None
            assert user.is_active is False

    @pytest.mark.asyncio
    async def test_confirm_report_warn_user(
        self, admin_client: AsyncClient, auth_client: AsyncClient
    ) -> None:
        """Test admin can confirm report with warn user action."""
        # Create a capsule and report it
        create_resp = await auth_client.post(
            "/api/v1/capsules",
            json={
                "title": "Warnable Content",
                "content": "Content to report",
                "latitude": 31.2844,
                "longitude": 121.2147,
                "visibility": "public",
                "unlock_type": "none",
            },
        )
        assert create_resp.status_code == 201
        capsule_id = create_resp.json()["id"]
        await auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")

        # Create a report
        report_resp = await auth_client.post(
            "/api/v1/reports",
            json={"capsule_id": capsule_id, "reason": "SPAM"},
        )
        assert report_resp.status_code == 201
        report_id = report_resp.json()["id"]

        # Confirm report with warn user action
        confirm_resp = await admin_client.post(
            f"/api/v1/admin/reports/{report_id}/process",
            json={
                "action": "confirm",
                "warn_creator": True,
            },
        )
        assert confirm_resp.status_code == 200

        # Verify AdminLog entry exists with warn action
        from app.database import engine

        async with AsyncSession(engine) as db:
            result = await db.execute(select(AdminLog))
            admin_logs = result.scalars().all()
            assert len(admin_logs) > 0

            # Verify the warn log entry
            warn_logs = [
                log
                for log in admin_logs
                if log.action_type == AdminActionType.report_confirm_user_warn
                and log.target_type == "report"
                and log.target_id == report_id
            ]
            assert len(warn_logs) > 0

    @pytest.mark.asyncio
    async def test_non_admin_forbidden(
        self, admin_client: AsyncClient, second_auth_client: AsyncClient
    ) -> None:
        """Test regular user cannot access admin endpoints."""
        # Create a report as regular user (second_auth_client)
        create_resp = await second_auth_client.post(
            "/api/v1/capsules",
            json={
                "title": "Test Capsule",
                "content": "Content",
                "latitude": 31.2844,
                "longitude": 121.2147,
                "visibility": "public",
                "unlock_type": "none",
            },
        )
        assert create_resp.status_code == 201
        capsule_id = create_resp.json()["id"]
        await second_auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")

        report_resp = await second_auth_client.post(
            "/api/v1/reports",
            json={"capsule_id": capsule_id, "reason": "SPAM"},
        )
        assert report_resp.status_code == 201
        report_id = report_resp.json()["id"]

        # Try to access admin endpoint as regular user
        list_resp = await second_auth_client.get("/api/v1/admin/reports/pending")
        assert list_resp.status_code == 403

        # Try to process report as regular user
        process_resp = await second_auth_client.post(
            f"/api/v1/admin/reports/{report_id}/process",
            json={"action": "dismiss"},
        )
        assert process_resp.status_code == 403

    @pytest.mark.asyncio
    async def test_admin_log_created(
        self, admin_client: AsyncClient, auth_client: AsyncClient
    ) -> None:
        """Verify AdminLog entry is created after admin actions."""
        # Create a capsule and report it
        create_resp = await auth_client.post(
            "/api/v1/capsules",
            json={
                "title": "Reported Capsule 3",
                "content": "Content to report",
                "latitude": 31.2844,
                "longitude": 121.2147,
                "visibility": "public",
                "unlock_type": "none",
            },
        )
        assert create_resp.status_code == 201
        capsule_id = create_resp.json()["id"]
        await auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")

        # Create a report
        report_resp = await auth_client.post(
            "/api/v1/reports",
            json={"capsule_id": capsule_id, "reason": "SPAM"},
        )
        assert report_resp.status_code == 201
        report_id = report_resp.json()["id"]

        # Dismiss the report
        await admin_client.post(
            f"/api/v1/admin/reports/{report_id}/process",
            json={"action": "dismiss"},
        )

        # Verify AdminLog entry exists
        from app.database import engine

        async with AsyncSession(engine) as db:
            result = await db.execute(select(AdminLog))
            admin_logs = result.scalars().all()
            assert len(admin_logs) > 0

            # Verify the dismiss log entry
            dismiss_logs = [
                log
                for log in admin_logs
                if log.action_type == AdminActionType.report_dismiss
                and log.target_type == "report"
                and log.target_id == report_id
            ]
            assert len(dismiss_logs) > 0

    @pytest.mark.asyncio
    async def test_process_nonexistent_report(self, admin_client: AsyncClient) -> None:
        """Test processing non-existent report returns 404."""
        resp = await admin_client.post(
            "/api/v1/admin/reports/99999/process",
            json={"action": "dismiss"},
        )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_process_already_processed_report(
        self, admin_client: AsyncClient, auth_client: AsyncClient
    ) -> None:
        """Test processing already processed report returns error."""
        # Create a capsule and report it
        create_resp = await auth_client.post(
            "/api/v1/capsules",
            json={
                "title": "Double Process Test",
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

        report_resp = await auth_client.post(
            "/api/v1/reports",
            json={"capsule_id": capsule_id, "reason": "SPAM"},
        )
        assert report_resp.status_code == 201
        report_id = report_resp.json()["id"]

        # Process the report
        await admin_client.post(
            f"/api/v1/admin/reports/{report_id}/process",
            json={"action": "dismiss"},
        )

        # Try to process again
        resp = await admin_client.post(
            f"/api/v1/admin/reports/{report_id}/process",
            json={"action": "dismiss"},
        )
        assert resp.status_code == 400
