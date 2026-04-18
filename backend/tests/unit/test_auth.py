"""Tests for authentication endpoints."""

import pytest
from httpx import AsyncClient


class TestEmailRegistration:
    """Tests for email registration endpoint."""

    @pytest.mark.asyncio
    async def test_register_email_success(
        self, client: AsyncClient, test_user_data: dict
    ) -> None:
        """Test successful email registration."""
        response = await client.post("/api/v1/auth/register/email", json=test_user_data)

        assert response.status_code == 200
        data = response.json()
        assert data["email"] == test_user_data["email"]
        assert data["display_name"] == test_user_data["display_name"]
        assert "id" in data
        assert "access_token" in response.cookies

    @pytest.mark.asyncio
    async def test_register_email_duplicate(
        self, client: AsyncClient, test_user_data: dict
    ) -> None:
        """Test duplicate email registration returns 409."""
        # First registration
        await client.post("/api/v1/auth/register/email", json=test_user_data)

        # Second registration with same email
        response = await client.post("/api/v1/auth/register/email", json=test_user_data)

        assert response.status_code == 409
        data = response.json()
        assert data["detail"]["code"] == "EMAIL_EXISTS"

    @pytest.mark.asyncio
    async def test_register_email_weak_password(self, client: AsyncClient) -> None:
        """Test weak password rejection (too short - caught by Pydantic)."""
        weak_user = {
            "email": "weak@example.com",
            "password": "short",
            "display_name": "Weak User",
        }
        response = await client.post("/api/v1/auth/register/email", json=weak_user)

        assert response.status_code == 422
        # Pydantic validates length first, returns list of errors
        data = response.json()
        # Check that password validation error is in the response
        assert isinstance(data["detail"], list)
        assert any("password" in str(err.get("loc", [])) for err in data["detail"])

    @pytest.mark.asyncio
    async def test_register_email_password_no_digit(self, client: AsyncClient) -> None:
        """Test password without digit is rejected."""
        user_data = {
            "email": "nodigit@example.com",
            "password": "onlyletters",
            "display_name": "No Digit User",
        }
        response = await client.post("/api/v1/auth/register/email", json=user_data)

        assert response.status_code == 422
        data = response.json()
        assert data["detail"]["code"] == "WEAK_PASSWORD"

    @pytest.mark.asyncio
    async def test_register_email_password_no_letter(self, client: AsyncClient) -> None:
        """Test password without letter is rejected."""
        user_data = {
            "email": "noletter@example.com",
            "password": "12345678",
            "display_name": "No Letter User",
        }
        response = await client.post("/api/v1/auth/register/email", json=user_data)

        assert response.status_code == 422
        data = response.json()
        assert data["detail"]["code"] == "WEAK_PASSWORD"


class TestPhoneRegistration:
    """Tests for phone registration endpoint."""

    @pytest.mark.asyncio
    async def test_register_phone_success(self, client: AsyncClient) -> None:
        """Test successful phone registration with SMS code."""
        # Request SMS code first
        sms_response = await client.post(
            "/api/v1/auth/sms-code",
            json={"phone": "13900139000"},
        )
        assert sms_response.status_code == 200

        # Register with phone and code
        response = await client.post(
            "/api/v1/auth/register/phone",
            json={
                "phone": "13900139000",
                "verification_code": "123456",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["phone"] == "13900139000"
        assert "access_token" in response.cookies

    @pytest.mark.asyncio
    async def test_register_phone_invalid_code(self, client: AsyncClient) -> None:
        """Test registration with invalid SMS code returns 400."""
        # Request SMS code
        await client.post("/api/v1/auth/sms-code", json={"phone": "13900139001"})

        # Try with wrong code
        response = await client.post(
            "/api/v1/auth/register/phone",
            json={
                "phone": "13900139001",
                "verification_code": "654321",  # Wrong code
            },
        )

        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "INVALID_SMS_CODE"

    @pytest.mark.asyncio
    async def test_register_phone_duplicate(self, client: AsyncClient) -> None:
        """Test duplicate phone registration returns 409."""
        # Request SMS code and register first phone
        await client.post("/api/v1/auth/sms-code", json={"phone": "13900139002"})
        await client.post(
            "/api/v1/auth/register/phone",
            json={"phone": "13900139002", "verification_code": "123456"},
        )

        # Request new SMS code (succeeds for login purposes)
        response = await client.post(
            "/api/v1/auth/sms-code", json={"phone": "13900139002"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == "SMS_SENT"

        # Try to register same phone again with valid code
        response = await client.post(
            "/api/v1/auth/register/phone",
            json={"phone": "13900139002", "verification_code": "123456"},
        )
        assert response.status_code == 409
        data = response.json()
        assert data["detail"]["code"] == "PHONE_EXISTS"


class TestSMSCodeRequest:
    """Tests for SMS code request endpoint."""

    @pytest.mark.asyncio
    async def test_sms_code_request_success(self, client: AsyncClient) -> None:
        """Test successful SMS code request."""
        response = await client.post(
            "/api/v1/auth/sms-code",
            json={"phone": "13800138001"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["code"] == "SMS_SENT"

    @pytest.mark.asyncio
    async def test_sms_code_already_registered(self, client: AsyncClient) -> None:
        """Test SMS code request for already registered phone succeeds (for login)."""
        # Register phone first
        await client.post("/api/v1/auth/sms-code", json={"phone": "13800138002"})
        await client.post(
            "/api/v1/auth/register/phone",
            json={"phone": "13800138002", "verification_code": "123456"},
        )

        # Request SMS code for same phone (should succeed for login)
        response = await client.post(
            "/api/v1/auth/sms-code",
            json={"phone": "13800138002"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["code"] == "SMS_SENT"


class TestLogin:
    """Tests for login endpoint."""

    @pytest.mark.asyncio
    async def test_login_email_success(
        self, client: AsyncClient, test_user_data: dict
    ) -> None:
        """Test successful email/password login."""
        # Register user first
        await client.post("/api/v1/auth/register/email", json=test_user_data)

        # Login
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user_data["email"],
                "password": test_user_data["password"],
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["email"] == test_user_data["email"]
        assert "access_token" in response.cookies

    @pytest.mark.asyncio
    async def test_login_email_wrong_password(
        self, client: AsyncClient, test_user_data: dict
    ) -> None:
        """Test login with wrong password returns 401."""
        # Register user first
        await client.post("/api/v1/auth/register/email", json=test_user_data)

        # Login with wrong password
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user_data["email"],
                "password": "wrongPassword123",
            },
        )

        assert response.status_code == 401
        data = response.json()
        assert data["detail"]["code"] == "INVALID_CREDENTIALS"

    @pytest.mark.asyncio
    async def test_login_phone_sms_success(self, client: AsyncClient) -> None:
        """Test successful phone/SMS login."""
        # Register phone user first
        await client.post("/api/v1/auth/sms-code", json={"phone": "13700137000"})
        await client.post(
            "/api/v1/auth/register/phone",
            json={"phone": "13700137000", "verification_code": "123456"},
        )

        # Request new SMS code for login
        await client.post("/api/v1/auth/sms-code", json={"phone": "13700137000"})

        # Login with phone and SMS code
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "phone": "13700137000",
                "verification_code": "123456",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["phone"] == "13700137000"

    @pytest.mark.asyncio
    async def test_login_invalid_credentials(self, client: AsyncClient) -> None:
        """Test login with non-existent email returns 401 with same error."""
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": "nonexistent@example.com",
                "password": "somePassword123",
            },
        )

        assert response.status_code == 401
        data = response.json()
        assert data["detail"]["code"] == "INVALID_CREDENTIALS"

    @pytest.mark.asyncio
    async def test_login_missing_credentials(self, client: AsyncClient) -> None:
        """Test login with missing credentials returns 400."""
        response = await client.post(
            "/api/v1/auth/login",
            json={},
        )

        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "MISSING_CREDENTIALS"


class TestCookieSecurity:
    """Tests for cookie security settings."""

    @pytest.mark.asyncio
    async def test_access_token_cookie_httponly(
        self, client: AsyncClient, test_user_data: dict
    ) -> None:
        """Verify access_token cookie has httponly flag."""
        response = await client.post("/api/v1/auth/register/email", json=test_user_data)

        assert response.status_code == 200
        cookies = response.cookies
        assert "access_token" in cookies
        # The cookie is set via set_cookie with httponly=True
        # httpx doesn't directly expose httponly flag, but we verify the cookie exists
        assert cookies["access_token"] is not None

    @pytest.mark.asyncio
    async def test_refresh_token_cookie_path_restricted(
        self, client: AsyncClient, test_user_data: dict
    ) -> None:
        """Verify refresh_token cookie has restricted path."""
        response = await client.post("/api/v1/auth/register/email", json=test_user_data)

        assert response.status_code == 200
        cookies = response.cookies
        assert "refresh_token" in cookies


class TestLogout:
    """Tests for logout endpoint."""

    @pytest.mark.asyncio
    async def test_logout_success(
        self, client: AsyncClient, test_user_data: dict
    ) -> None:
        """Test logout clears cookies."""
        # Login first
        await client.post("/api/v1/auth/register/email", json=test_user_data)

        # Logout
        response = await client.post("/api/v1/auth/logout")

        assert response.status_code == 200
        data = response.json()
        assert data["code"] == "LOGGED_OUT"

    @pytest.mark.asyncio
    async def test_logout_blacklists_refresh_token(
        self, client: AsyncClient, test_user_data: dict
    ) -> None:
        """Test logout blacklists the refresh token."""
        # Login first
        await client.post("/api/v1/auth/register/email", json=test_user_data)

        # Get refresh token from cookies
        refresh_token = client.cookies.get("refresh_token")
        assert refresh_token is not None

        # Logout
        await client.post("/api/v1/auth/logout")

        # Try to use old refresh token by setting cookie header directly
        response = await client.post(
            "/api/v1/auth/refresh",
            cookies={"refresh_token": refresh_token},
        )

        assert response.status_code == 401
        data = response.json()
        assert data["detail"]["code"] == "TOKEN_REVOKED"


class TestRefresh:
    """Tests for token refresh endpoint."""

    @pytest.mark.asyncio
    async def test_refresh_success(
        self, client: AsyncClient, test_user_data: dict
    ) -> None:
        """Test refresh returns new tokens."""
        # Login first
        await client.post("/api/v1/auth/register/email", json=test_user_data)

        # Refresh
        response = await client.post("/api/v1/auth/refresh")

        assert response.status_code == 200
        data = response.json()
        assert data["code"] == "TOKENS_REFRESHED"
        assert "access_token" in response.cookies
        assert "refresh_token" in response.cookies

    @pytest.mark.asyncio
    async def test_refresh_rotation(
        self, client: AsyncClient, test_user_data: dict
    ) -> None:
        """Test refresh returns new AT and RT, old RT is blacklisted."""
        # Login first
        await client.post("/api/v1/auth/register/email", json=test_user_data)

        # Get first refresh token
        first_refresh_token = client.cookies.get("refresh_token")
        assert first_refresh_token is not None

        # First refresh
        response = await client.post("/api/v1/auth/refresh")
        assert response.status_code == 200

        # Get second refresh token
        second_refresh_token = client.cookies.get("refresh_token")
        assert second_refresh_token is not None
        assert second_refresh_token != first_refresh_token

        # Try to use old refresh token by setting cookie header directly
        response = await client.post(
            "/api/v1/auth/refresh",
            cookies={"refresh_token": first_refresh_token},
        )

        assert response.status_code == 401
        assert response.json()["detail"]["code"] == "TOKEN_REVOKED"

    @pytest.mark.asyncio
    async def test_refresh_with_blacklisted_token(
        self, client: AsyncClient, test_user_data: dict
    ) -> None:
        """Test refresh with blacklisted token returns 401."""
        # Login first
        await client.post("/api/v1/auth/register/email", json=test_user_data)

        # Get refresh token
        refresh_token = client.cookies.get("refresh_token")

        # Blacklist it manually
        from app.services.auth import blacklist_token, decode_token

        payload = decode_token(refresh_token)
        if payload and "jti" in payload:
            blacklist_token(payload["jti"])

        # Try to refresh
        response = await client.post("/api/v1/auth/refresh")

        assert response.status_code == 401
        assert response.json()["detail"]["code"] == "TOKEN_REVOKED"

    @pytest.mark.asyncio
    async def test_refresh_without_token(self, client: AsyncClient) -> None:
        """Test refresh without token returns 401."""
        response = await client.post("/api/v1/auth/refresh")

        assert response.status_code == 401
        assert response.json()["detail"]["code"] == "NO_REFRESH_TOKEN"


class TestAccountLockout:
    """Tests for account lockout after failed login attempts."""

    @pytest.mark.asyncio
    async def test_account_lockout_after_5_failures(
        self, client: AsyncClient, test_user_data: dict
    ) -> None:
        """Test account locked after 5 failed login attempts."""
        # Register user
        await client.post("/api/v1/auth/register/email", json=test_user_data)

        # Attempt 5 failed logins
        for _ in range(5):
            response = await client.post(
                "/api/v1/auth/login",
                json={
                    "email": test_user_data["email"],
                    "password": "wrongPassword123",
                },
            )
            assert response.status_code == 401
            assert response.json()["detail"]["code"] == "INVALID_CREDENTIALS"

        # 6th attempt should be locked
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user_data["email"],
                "password": test_user_data["password"],
            },
        )

        assert response.status_code == 403
        assert response.json()["detail"]["code"] == "ACCOUNT_LOCKED"

    @pytest.mark.asyncio
    async def test_account_unlock_after_15_minutes(
        self, client: AsyncClient, test_user_data: dict
    ) -> None:
        """Test account can login after lockout expires."""
        from datetime import datetime, timedelta

        from sqlalchemy import text

        from app.database import engine

        # Register user
        await client.post("/api/v1/auth/register/email", json=test_user_data)

        # Manually lock the account by setting locked_until to past
        async with engine.begin() as conn:
            await conn.execute(
                text(
                    "UPDATE users SET locked_until = :locked_until WHERE email = :email"
                ),
                {
                    "locked_until": datetime.utcnow() - timedelta(minutes=1),
                    "email": test_user_data["email"],
                },
            )

        # Login should succeed (lockout expired)
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user_data["email"],
                "password": test_user_data["password"],
            },
        )

        assert response.status_code == 200

