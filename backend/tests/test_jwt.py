"""Unit tests for JWT token service functions."""

import pytest

from app.services.auth import (
    blacklist_token,
    create_access_token,
    create_password_reset_token,
    create_refresh_token,
    decode_token,
    is_token_blacklisted,
)


class TestAccessTokenCreation:
    """Tests for access token creation."""

    def test_create_access_token_returns_valid_jwt(self) -> None:
        """Create AT, decode it, verify sub, type, exp."""
        token, jti = create_access_token(user_id=1)

        assert token is not None
        assert jti is not None
        assert len(jti) == 36  # UUID format

        payload = decode_token(token)
        assert payload is not None
        assert payload["sub"] == "1"
        assert payload["type"] == "access"
        assert "exp" in payload
        assert "iat" in payload
        assert "jti" in payload

    def test_create_access_token_unique_jti(self) -> None:
        """Each access token has unique jti."""
        token1, jti1 = create_access_token(user_id=1)
        token2, jti2 = create_access_token(user_id=1)

        assert jti1 != jti2


class TestRefreshTokenCreation:
    """Tests for refresh token creation."""

    def test_create_refresh_token_returns_valid_jwt(self) -> None:
        """Create RT, verify type=='refresh'."""
        token, jti = create_refresh_token(user_id=1)

        assert token is not None
        assert jti is not None

        payload = decode_token(token)
        assert payload is not None
        assert payload["sub"] == "1"
        assert payload["type"] == "refresh"
        assert "exp" in payload


class TestTokenDecoding:
    """Tests for token decoding."""

    def test_decode_expired_token_returns_none(self) -> None:
        """Create token with past expiry, decode returns None."""
        # Create a token that's already expired by manipulating it
        # We'll test this by using a malformed/expired token string
        import time

        from jose import jwt

        from app.config import settings

        # Create an expired token manually
        expired_payload = {
            "sub": "1",
            "exp": 0,  # Already expired
            "iat": 0,
            "jti": "test-jti",
            "type": "access",
        }
        expired_token = jwt.encode(expired_payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

        result = decode_token(expired_token)
        assert result is None

    def test_decode_invalid_token_returns_none(self) -> None:
        """Decode garbage string -> None."""
        result = decode_token("not-a-valid-token")
        assert result is None

    def test_decode_wrong_signature_returns_none(self) -> None:
        """Decode token with wrong signature -> None."""
        from jose import jwt

        payload = {
            "sub": "1",
            "exp": 9999999999,
            "iat": 1234567890,
            "jti": "test-jti",
            "type": "access",
        }
        # Sign with wrong key
        token = jwt.encode(payload, "wrong-secret-key", algorithm="HS256")

        result = decode_token(token)
        assert result is None


class TestTokenBlacklist:
    """Tests for token blacklist."""

    def test_token_blacklist(self) -> None:
        """Blacklist a jti, verify is_token_blacklisted returns True."""
        jti = "test-jti-for-blacklist"

        # Initially not blacklisted
        assert not is_token_blacklisted(jti)

        # Blacklist it
        blacklist_token(jti)

        # Now it should be blacklisted
        assert is_token_blacklisted(jti)

    def test_token_not_blacklisted(self) -> None:
        """Check random jti -> False."""
        jti = "random-jti-not-in-blacklist"

        result = is_token_blacklisted(jti)
        assert not result


class TestPasswordResetToken:
    """Tests for password reset token creation."""

    def test_create_password_reset_token(self) -> None:
        """Create reset token, decode, verify type=='password_reset'."""
        token = create_password_reset_token(user_id=1)

        assert token is not None

        payload = decode_token(token)
        assert payload is not None
        assert payload["sub"] == "1"
        assert payload["type"] == "password_reset"
        assert "exp" in payload
        assert "jti" in payload

    def test_password_reset_token_expiry(self) -> None:
        """Create reset token, verify exp is ~5 minutes from now."""
        from datetime import datetime, timezone

        token = create_password_reset_token(user_id=1)
        payload = decode_token(token)

        assert payload is not None
        exp = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
        now = datetime.now(timezone.utc)

        # Should be about 5 minutes from now
        delta = exp - now
        # Allow 10 seconds tolerance
        assert 4 * 60 <= delta.total_seconds() <= 5 * 60 + 10
