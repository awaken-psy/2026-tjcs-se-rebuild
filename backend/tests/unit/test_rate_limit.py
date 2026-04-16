"""Rate limiting tests for presigned URL endpoints.

Per D-26: Rate limit presigned URL endpoints to 20 requests/minute per user.
"""

import pytest
from unittest.mock import AsyncMock, patch

from app.services.rate_limit import (
    check_rate_limit,
    enforce_rate_limit,
    clear_rate_limits,
)


class TestRateLimitService:
    """Tests for the in-memory rate limiting service."""

    def setup_method(self):
        """Clear rate limits before each test."""
        clear_rate_limits()

    def test_check_rate_limit_within_limit(self):
        """Test that requests within limit return True."""
        user_id = 1

        # First 20 requests should pass
        for i in range(20):
            result = check_rate_limit(user_id, limit=20, window=60)
            assert result is True, f"Request {i+1} should be within limit"

    def test_check_rate_limit_exceeded(self):
        """Test that requests exceeding limit return False."""
        user_id = 1

        # Make 20 requests
        for _ in range(20):
            check_rate_limit(user_id, limit=20, window=60)

        # 21st request should fail
        result = check_rate_limit(user_id, limit=20, window=60)
        assert result is False

    def test_check_rate_limit_per_user(self):
        """Test that rate limits are per-user, not global."""
        user1 = 1
        user2 = 2

        # User 1 makes 20 requests (hits limit)
        for _ in range(20):
            check_rate_limit(user1, limit=20, window=60)

        # User 2 should still be able to make requests
        result = check_rate_limit(user2, limit=20, window=60)
        assert result is True

        # User 1 is blocked
        result = check_rate_limit(user1, limit=20, window=60)
        assert result is False

    def test_check_rate_limit_window_resets(self):
        """Test that rate limit window resets after time passes."""
        user_id = 1

        # Make 20 requests
        for _ in range(20):
            check_rate_limit(user_id, limit=20, window=60)

        # Should be blocked
        assert check_rate_limit(user_id, limit=20, window=60) is False

        # Manually expire the window by manipulating the storage
        from collections import defaultdict
        from datetime import datetime, timedelta, timezone

        # Access the internal storage and clear it
        from app.services import rate_limit
        rate_limit._rate_limit_storage[user_id].clear()

        # Should now be able to make requests again
        result = check_rate_limit(user_id, limit=20, window=60)
        assert result is True

    def test_enforce_rate_limit_within_limit(self):
        """Test that enforce_rate_limit does not raise when within limit."""
        user_id = 1

        # Should not raise
        for _ in range(20):
            enforce_rate_limit(user_id, limit=20, window=60)

    def test_enforce_rate_limit_exceeded(self):
        """Test that enforce_rate_limit raises HTTPException when exceeded."""
        from fastapi import HTTPException

        user_id = 1

        # Make 20 requests
        for _ in range(20):
            check_rate_limit(user_id, limit=20, window=60)

        # 21st request should raise
        with pytest.raises(HTTPException) as exc_info:
            enforce_rate_limit(user_id, limit=20, window=60)

        assert exc_info.value.status_code == 429
        assert exc_info.value.detail["code"] == "RATE_LIMIT_EXCEEDED"

    def test_enforce_rate_limit_custom_limit(self):
        """Test that custom limits work correctly."""
        user_id = 1

        # Custom limit of 3
        for _ in range(3):
            enforce_rate_limit(user_id, limit=3, window=60)

        # 4th request should raise
        with pytest.raises(Exception) as exc_info:
            enforce_rate_limit(user_id, limit=3, window=60)

        assert exc_info.value.status_code == 429


class TestRateLimitEndpoint:
    """Tests for rate limiting on API endpoints."""

    def setup_method(self):
        """Clear rate limits before each test."""
        clear_rate_limits()

    @pytest.mark.asyncio
    async def test_presign_capsule_rate_limit_exceeded(self, auth_client):
        """POST /media/capsules/{id}/presign returns 429 after 20 requests."""
        from httpx import AsyncClient

        # Register and create a capsule
        register_response = await auth_client.post(
            "/api/v1/auth/register/email",
            json={
                "email": "ratelimit@example.com",
                "password": "testPass123",
                "display_name": "Rate Limit Test",
            },
        )
        assert register_response.status_code == 200

        capsule_response = await auth_client.post(
            "/api/v1/capsules",
            json={
                "title": "Test Capsule",
                "content": "Test content",
                "latitude": 31.2844,
                "longitude": 121.2147,
                "visibility": "private",
                "unlock_type": "none",
            },
        )
        assert capsule_response.status_code == 201
        capsule_id = capsule_response.json()["id"]

        # Mock MinIO service
        with patch("app.api.v1.media.get_minio_service") as mock_minio_getter:
            mock_minio = AsyncMock()
            mock_minio.presigned_put_url = AsyncMock(
                return_value="https://minio.example.com/presigned-upload-url"
            )
            mock_minio_getter.return_value = mock_minio

            # Make 20 requests (should all succeed)
            for i in range(20):
                response = await auth_client.post(
                    f"/api/v1/media/capsules/{capsule_id}/presign",
                    json={
                        "filename": f"test{i}.jpg",
                        "content_type": "image/jpeg",
                    },
                )
                assert response.status_code == 200, f"Request {i+1} should succeed"

            # 21st request should return 429
            response = await auth_client.post(
                f"/api/v1/media/capsules/{capsule_id}/presign",
                json={
                    "filename": "test21.jpg",
                    "content_type": "image/jpeg",
                },
            )
            assert response.status_code == 429
            data = response.json()
            assert data["detail"]["code"] == "RATE_LIMIT_EXCEEDED"

    @pytest.mark.asyncio
    async def test_avatar_presign_rate_limit_exceeded(self, auth_client):
        """POST /users/me/avatar/presign returns 429 after 20 requests."""
        clear_rate_limits()

        # Register user
        await auth_client.post(
            "/api/v1/auth/register/email",
            json={
                "email": "avatar-ratelimit@example.com",
                "password": "testPass123",
                "display_name": "Avatar Rate Limit Test",
            },
        )

        # Mock MinIO service
        with patch("app.api.v1.avatars.get_minio_service") as mock_minio_getter:
            mock_minio = AsyncMock()
            mock_minio.presigned_put_url = AsyncMock(
                return_value="https://minio.example.com/avatar-presigned-url"
            )
            mock_minio_getter.return_value = mock_minio

            # Make 20 requests (should all succeed)
            for i in range(20):
                response = await auth_client.post(
                    "/api/v1/users/me/avatar/presign",
                    json={
                        "filename": f"avatar{i}.jpg",
                        "content_type": "image/jpeg",
                    },
                )
                assert response.status_code == 200, f"Request {i+1} should succeed"

            # 21st request should return 429
            response = await auth_client.post(
                "/api/v1/users/me/avatar/presign",
                json={
                    "filename": "avatar21.jpg",
                    "content_type": "image/jpeg",
                },
            )
            assert response.status_code == 429
            data = response.json()
            assert data["detail"]["code"] == "RATE_LIMIT_EXCEEDED"

    @pytest.mark.asyncio
    async def test_rate_limit_per_user_independent(self, client, auth_client, second_auth_client):
        """Test that rate limits are independent per user."""
        clear_rate_limits()

        # User 1 creates a capsule
        response = await auth_client.post(
            "/api/v1/auth/register/email",
            json={
                "email": "user1-rl@example.com",
                "password": "testPass123",
                "display_name": "User 1",
            },
        )
        capsule_response = await auth_client.post(
            "/api/v1/capsules",
            json={
                "title": "User 1 Capsule",
                "content": "Test content",
                "latitude": 31.2844,
                "longitude": 121.2147,
                "visibility": "private",
                "unlock_type": "none",
            },
        )
        capsule_id = capsule_response.json()["id"]

        # User 2 creates a different capsule
        await second_auth_client.post(
            "/api/v1/auth/register/email",
            json={
                "email": "user2-rl@example.com",
                "password": "testPass123",
                "display_name": "User 2",
            },
        )
        capsule2_response = await second_auth_client.post(
            "/api/v1/capsules",
            json={
                "title": "User 2 Capsule",
                "content": "Test content",
                "latitude": 31.2844,
                "longitude": 121.2147,
                "visibility": "private",
                "unlock_type": "none",
            },
        )
        capsule2_id = capsule2_response.json()["id"]

        # Mock MinIO for both clients
        with patch("app.api.v1.media.get_minio_service") as mock_minio_getter:
            mock_minio = AsyncMock()
            mock_minio.presigned_put_url = AsyncMock(
                return_value="https://minio.example.com/presigned-upload-url"
            )
            mock_minio_getter.return_value = mock_minio

            # User 1 makes 20 requests
            for i in range(20):
                response = await auth_client.post(
                    f"/api/v1/media/capsules/{capsule_id}/presign",
                    json={
                        "filename": f"test{i}.jpg",
                        "content_type": "image/jpeg",
                    },
                )
                assert response.status_code == 200

            # User 1's 21st request should be rate limited
            response = await auth_client.post(
                f"/api/v1/media/capsules/{capsule_id}/presign",
                json={
                    "filename": "test21.jpg",
                    "content_type": "image/jpeg",
                },
            )
            assert response.status_code == 429

            # User 2 should still be able to make requests (not rate limited)
            response = await second_auth_client.post(
                f"/api/v1/media/capsules/{capsule2_id}/presign",
                json={
                    "filename": "user2-test.jpg",
                    "content_type": "image/jpeg",
                },
            )
            assert response.status_code == 200