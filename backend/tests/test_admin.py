"""
Phase 8: Admin Dashboard - Admin API Tests
Tests for admin report processing endpoints and statistics/logs.
"""
from datetime import datetime, timedelta, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import engine
from app.models.admin_log import AdminActionType, AdminLog
from app.models.capsule import Capsule, CapsuleStatus
from app.models.report import Report, ReportStatus
from app.models.user import User, UserRole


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


class TestAdminUserManagement:
    """Tests for admin user management functionality."""

    @pytest.mark.asyncio
    async def test_admin_search_users_by_id(
        self, admin_client: AsyncClient, second_auth_client: AsyncClient
    ) -> None:
        """Test admin can search user by ID."""
        # Get the second user's ID
        me_resp = await second_auth_client.get("/api/v1/users/me")
        user_id = me_resp.json()["id"]

        # Search by ID
        search_resp = await admin_client.get("/api/v1/admin/users", params={"query": str(user_id)})
        assert search_resp.status_code == 200
        data = search_resp.json()
        assert "items" in data
        assert len(data["items"]) == 1
        assert data["items"][0]["id"] == user_id

    @pytest.mark.asyncio
    async def test_admin_search_users_by_email(
        self, admin_client: AsyncClient, second_auth_client: AsyncClient
    ) -> None:
        """Test admin can search user by email."""
        # Search by email
        search_resp = await admin_client.get(
            "/api/v1/admin/users", params={"query": "second@example.com"}
        )
        assert search_resp.status_code == 200
        data = search_resp.json()
        assert "items" in data
        assert len(data["items"]) == 1
        assert data["items"][0]["email"] == "second@example.com"

    @pytest.mark.asyncio
    async def test_admin_search_users_by_phone(
        self, admin_client: AsyncClient, auth_client: AsyncClient
    ) -> None:
        """Test admin can search user by phone."""
        # Register a user with phone
        # First, set up SMS code
        from app.services.sms import _sms_service_instance

        if _sms_service_instance is not None:
            _sms_service_instance._codes.clear()
        else:
            pytest.skip("SMS service not initialized")

        _sms_service_instance._codes["13123456789"] = "123456"

        phone_resp = await auth_client.post(
            "/api/v1/auth/register/phone",
            json={"phone": "13123456789", "verification_code": "123456"},
        )
        assert phone_resp.status_code == 201

        # Search by phone
        search_resp = await admin_client.get(
            "/api/v1/admin/users", params={"query": "13123456789"}
        )
        assert search_resp.status_code == 200
        data = search_resp.json()
        assert "items" in data
        assert len(data["items"]) == 1
        assert data["items"][0]["phone"] == "13123456789"

    @pytest.mark.asyncio
    async def test_admin_search_users_no_results(
        self, admin_client: AsyncClient
    ) -> None:
        """Test admin searches with non-existent query, verify empty list."""
        search_resp = await admin_client.get(
            "/api/v1/admin/users", params={"query": "nonexistent@example.com"}
        )
        assert search_resp.status_code == 200
        data = search_resp.json()
        assert "items" in data
        assert len(data["items"]) == 0

    @pytest.mark.asyncio
    async def test_admin_ban_user(
        self, admin_client: AsyncClient, second_auth_client: AsyncClient
    ) -> None:
        """Test admin can ban user (is_active becomes false)."""
        # Get the second user's ID
        me_resp = await second_auth_client.get("/api/v1/users/me")
        user_id = me_resp.json()["id"]

        # Ban the user
        ban_resp = await admin_client.post(f"/api/v1/admin/users/{user_id}/ban")
        assert ban_resp.status_code == 200
        data = ban_resp.json()
        assert data["is_active"] is False

        # Verify is_active is False in DB
        async with AsyncSession(engine) as db:
            result = await db.execute(select(User).where(User.id == user_id))
            user = result.scalar_one_or_none()
            assert user is not None
            assert user.is_active is False

        # Verify AdminLog created
        log_result = await db.execute(select(AdminLog).where(AdminLog.target_id == user_id))
        logs = log_result.scalars().all()
        assert len(logs) > 0
        ban_logs = [log for log in logs if log.action_type == AdminActionType.user_ban]
        assert len(ban_logs) > 0

    @pytest.mark.asyncio
    async def test_admin_unban_user(
        self, admin_client: AsyncClient, second_auth_client: AsyncClient
    ) -> None:
        """Test admin can unban user (is_active becomes true)."""
        # Get the second user's ID
        me_resp = await second_auth_client.get("/api/v1/users/me")
        user_id = me_resp.json()["id"]

        # First ban the user
        await admin_client.post(f"/api/v1/admin/users/{user_id}/ban")

        # Now unban the user
        unban_resp = await admin_client.post(f"/api/v1/admin/users/{user_id}/unban")
        assert unban_resp.status_code == 200
        data = unban_resp.json()
        assert data["is_active"] is True

        # Verify is_active is True in DB
        async with AsyncSession(engine) as db:
            result = await db.execute(select(User).where(User.id == user_id))
            user = result.scalar_one_or_none()
            assert user is not None
            assert user.is_active is True

        # Verify AdminLog created
        log_result = await db.execute(select(AdminLog).where(AdminLog.target_id == user_id))
        logs = log_result.scalars().all()
        assert len(logs) > 0
        unban_logs = [log for log in logs if log.action_type == AdminActionType.user_unban]
        assert len(unban_logs) > 0

    @pytest.mark.asyncio
    async def test_banned_user_login_403(
        self, admin_client: AsyncClient, second_auth_client: AsyncClient
    ) -> None:
        """Test banned user receives 403 on login."""
        # Get the second user's ID
        me_resp = await second_auth_client.get("/api/v1/users/me")
        user_id = me_resp.json()["id"]

        # Ban the user
        ban_resp = await admin_client.post(f"/api/v1/admin/users/{user_id}/ban")
        assert ban_resp.status_code == 200
        assert ban_resp.json()["is_active"] is False

        # Verify user is banned in DB
        async with AsyncSession(engine) as db:
            result = await db.execute(select(User).where(User.id == user_id))
            user = result.scalar_one_or_none()
            assert user is not None
            assert user.is_active is False

        # Create a fresh client without cookies to test fresh login
        from httpx import ASGITransport
        from app.main import app

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as fresh_client:
            # Try to login with banned account
            login_resp = await fresh_client.post(
                "/api/v1/auth/login",
                json={"email": "second@example.com", "password": "secondPass123"},
            )
            assert login_resp.status_code == 403
            error_data = login_resp.json()
            # The error response might be nested or flat
            if isinstance(error_data, dict):
                code = error_data.get("code") or error_data.get("detail", {}).get("code")
                assert code == "ACCOUNT_DEACTIVATED"

    @pytest.mark.asyncio
    async def test_non_admin_cannot_ban(
        self, auth_client: AsyncClient, second_auth_client: AsyncClient
    ) -> None:
        """Test regular user cannot ban another user."""
        # Get the second user's ID
        me_resp = await second_auth_client.get("/api/v1/users/me")
        user_id = me_resp.json()["id"]

        # Try to ban as regular user
        ban_resp = await auth_client.post(f"/api/v1/admin/users/{user_id}/ban")
        assert ban_resp.status_code == 403


class TestAdminStatsAndLogs:
    """Tests for admin statistics and logs endpoints."""

    @pytest.mark.asyncio
    async def test_get_system_stats(
        self, admin_client: AsyncClient, auth_client: AsyncClient, second_auth_client: AsyncClient
    ) -> None:
        """Test admin can get system statistics with all 4 metrics."""
        # Create multiple users using separate clients
        from httpx import ASGITransport
        from app.main import app

        # Third user client
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as third_client:
            await third_client.post(
                "/api/v1/auth/register/email",
                json={"email": "user3@example.com", "password": "testPass123", "display_name": "User 3"},
            )

        # Create capsules (some deleted, some unlocked) using second_auth_client
        for i in range(5):
            create_resp = await second_auth_client.post(
                "/api/v1/capsules",
                json={
                    "title": f"Capsule {i}",
                    "content": f"Content {i}",
                    "latitude": 31.2844,
                    "longitude": 121.2147,
                    "visibility": "public",
                    "unlock_type": "none",
                },
            )
            capsule_id = create_resp.json()["id"]
            await second_auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")

            # Delete capsule 2 and 3
            if i in [2, 3]:
                await second_auth_client.delete(f"/api/v1/capsules/{capsule_id}")

        # Get system stats
        resp = await admin_client.get("/api/v1/admin/stats")
        assert resp.status_code == 200
        data = resp.json()

        # Verify all 4 metrics are present
        assert "total_users" in data
        assert "total_capsules" in data
        assert "daily_active_users" in data
        assert "daily_unlock_events" in data

        # Verify counts are correct (admin, second user, third user = 3 users)
        assert data["total_users"] >= 3
        assert data["total_capsules"] == 3  # 5 created - 2 deleted
        assert isinstance(data["daily_active_users"], int)
        assert isinstance(data["daily_unlock_events"], int)

    @pytest.mark.asyncio
    async def test_stats_exclude_deleted_capsules(
        self, admin_client: AsyncClient, second_auth_client: AsyncClient
    ) -> None:
        """Test that total_capsules excludes deleted capsules."""
        # Create 10 capsules
        capsule_ids = []
        for i in range(10):
            create_resp = await second_auth_client.post(
                "/api/v1/capsules",
                json={
                    "title": f"Capsule {i}",
                    "content": f"Content {i}",
                    "latitude": 31.2844,
                    "longitude": 121.2147,
                    "visibility": "public",
                    "unlock_type": "none",
                },
            )
            capsule_id = create_resp.json()["id"]
            capsule_ids.append(capsule_id)
            await second_auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")

        # Delete 4 of them
        for capsule_id in capsule_ids[:4]:
            await second_auth_client.delete(f"/api/v1/capsules/{capsule_id}")

        # Get stats
        resp = await admin_client.get("/api/v1/admin/stats")
        assert resp.status_code == 200
        data = resp.json()

        # Should only count 6 non-deleted capsules
        assert data["total_capsules"] == 6

    @pytest.mark.asyncio
    async def test_dau_calculation(
        self, admin_client: AsyncClient, second_auth_client: AsyncClient
    ) -> None:
        """Test that daily_active_users counts only users with today's updated_at."""
        from app.database import engine

        today = datetime.now(timezone.utc).date()
        yesterday = today - timedelta(days=1)

        async with AsyncSession(engine) as db:
            # Get the admin user and update updated_at to yesterday
            admin_result = await db.execute(select(User).where(User.role == UserRole.admin))
            admin_user = admin_result.scalar_one_or_none()
            if admin_user:
                # Use timezone-naive datetime to match database column type
                admin_user.updated_at = datetime.combine(yesterday, datetime.min.time())
                await db.commit()

            # Get the second user and update to today
            me_resp = await second_auth_client.get("/api/v1/users/me")
            user_id = me_resp.json()["id"]
            user_result = await db.execute(select(User).where(User.id == user_id))
            user = user_result.scalar_one_or_none()
            if user:
                # Use timezone-naive datetime to match database column type
                user.updated_at = datetime.now()
                await db.commit()

        # Get stats
        resp = await admin_client.get("/api/v1/admin/stats")
        assert resp.status_code == 200
        data = resp.json()

        # Should count only users with today's updated_at
        assert data["daily_active_users"] >= 1  # At least the second user

    @pytest.mark.asyncio
    async def test_daily_unlock_events(
        self, admin_client: AsyncClient, second_auth_client: AsyncClient
    ) -> None:
        """Test that daily_unlock_events counts only capsules unlocked today."""
        from app.database import engine
        from geoalchemy2 import WKTElement

        today = datetime.now(timezone.utc).date()
        yesterday = today - timedelta(days=1)

        async with AsyncSession(engine) as db:
            me_resp = await second_auth_client.get("/api/v1/users/me")
            user_id = me_resp.json()["id"]

            # Create 3 capsules unlocked yesterday
            for i in range(3):
                capsule = Capsule(
                    title=f"Yesterday Capsule {i}",
                    content=f"Content {i}",
                    location=WKTElement("POINT(121.2147 31.2844)", srid=4326),
                    visibility="public",
                    status=CapsuleStatus.unlocked,
                    unlock_type="time",
                    unlock_at=datetime.combine(yesterday, datetime.min.time()).replace(tzinfo=timezone.utc),
                    created_at=datetime.combine(yesterday, datetime.min.time()).replace(tzinfo=timezone.utc),
                    updated_at=datetime.combine(yesterday, datetime.min.time()).replace(tzinfo=timezone.utc),
                    creator_id=user_id,
                )
                db.add(capsule)

            # Create 2 capsules unlocked today
            for i in range(2):
                capsule = Capsule(
                    title=f"Today Capsule {i}",
                    content=f"Content {i}",
                    location=WKTElement("POINT(121.2147 31.2844)", srid=4326),
                    visibility="public",
                    status=CapsuleStatus.unlocked,
                    unlock_type="time",
                    unlock_at=datetime.now(timezone.utc),
                    created_at=datetime.now(timezone.utc),
                    updated_at=datetime.now(timezone.utc),
                    creator_id=user_id,
                )
                db.add(capsule)

            await db.commit()

        # Get stats
        resp = await admin_client.get("/api/v1/admin/stats")
        assert resp.status_code == 200
        data = resp.json()

        # Should count only today's unlocks
        assert data["daily_unlock_events"] == 2

    @pytest.mark.asyncio
    async def test_list_admin_logs(
        self, admin_client: AsyncClient, second_auth_client: AsyncClient
    ) -> None:
        """Test admin can list action logs with admin name, action type, timestamp."""
        # Create a capsule and report it to generate some admin logs
        create_resp = await second_auth_client.post(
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
        capsule_id = create_resp.json()["id"]
        await second_auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")

        report_resp = await second_auth_client.post(
            "/api/v1/reports",
            json={"capsule_id": capsule_id, "reason": "SPAM"},
        )
        report_id = report_resp.json()["id"]

        # Dismiss the report (creates an admin log)
        await admin_client.post(
            f"/api/v1/admin/reports/{report_id}/process",
            json={"action": "dismiss"},
        )

        # List admin logs
        resp = await admin_client.get("/api/v1/admin/logs")
        assert resp.status_code == 200
        data = resp.json()

        # Verify response structure
        assert "items" in data
        assert "total" in data
        assert "page" in data
        assert "page_size" in data
        assert len(data["items"]) > 0

        # Verify log entry has required fields
        log = data["items"][0]
        assert "id" in log
        assert "admin_id" in log
        assert "admin_name" in log
        assert "action_type" in log
        assert "target_type" in log
        assert "target_id" in log
        assert "created_at" in log

        # Verify the dismiss log is present
        dismiss_logs = [
            log for log in data["items"]
            if log["action_type"] == "report_dismiss"
            and log["target_type"] == "report"
            and log["target_id"] == report_id
        ]
        assert len(dismiss_logs) > 0

    @pytest.mark.asyncio
    async def test_admin_logs_pagination(
        self, admin_client: AsyncClient, second_auth_client: AsyncClient
    ) -> None:
        """Test admin logs pagination works correctly."""
        from app.database import engine

        # Create 25 admin log entries by creating and processing multiple reports
        for i in range(25):
            create_resp = await second_auth_client.post(
                "/api/v1/capsules",
                json={
                    "title": f"Reported Capsule {i}",
                    "content": f"Content to report {i}",
                    "latitude": 31.2844,
                    "longitude": 121.2147,
                    "visibility": "public",
                    "unlock_type": "none",
                },
            )
            capsule_id = create_resp.json()["id"]
            await second_auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")

            report_resp = await second_auth_client.post(
                "/api/v1/reports",
                json={"capsule_id": capsule_id, "reason": "SPAM"},
            )
            report_id = report_resp.json()["id"]

            # Dismiss the report
            await admin_client.post(
                f"/api/v1/admin/reports/{report_id}/process",
                json={"action": "dismiss"},
            )

        # Get first page (default page_size=20)
        resp = await admin_client.get("/api/v1/admin/logs?page=1&page_size=20")
        assert resp.status_code == 200
        data = resp.json()

        assert data["total"] >= 25
        assert data["page"] == 1
        assert data["page_size"] == 20
        assert len(data["items"]) == 20

        # Get second page
        resp = await admin_client.get("/api/v1/admin/logs?page=2&page_size=20")
        assert resp.status_code == 200
        data = resp.json()

        assert data["total"] >= 25
        assert data["page"] == 2
        assert data["page_size"] == 20
        assert len(data["items"]) >= 5  # At least 5 remaining items

    @pytest.mark.asyncio
    async def test_non_admin_cannot_access_stats(
        self, auth_client: AsyncClient
    ) -> None:
        """Test regular user cannot access stats endpoint."""
        resp = await auth_client.get("/api/v1/admin/stats")
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_non_admin_cannot_access_logs(
        self, auth_client: AsyncClient
    ) -> None:
        """Test regular user cannot access logs endpoint."""
        resp = await auth_client.get("/api/v1/admin/logs")
        assert resp.status_code == 403
