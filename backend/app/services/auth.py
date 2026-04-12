"""Authentication service for password hashing and JWT token management."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from jose import JWTError, ExpiredSignatureError, jwt
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.schemas.auth import TokenPair

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Token blacklist for logout (in-memory for dev, D-09)
# In production, this should be Redis or database-backed
_token_blacklist: set[str] = set()


def blacklist_token(jti: str) -> None:
    """Add token jti to blacklist."""
    _token_blacklist.add(jti)


def is_token_blacklisted(jti: str) -> bool:
    """Check if token jti is blacklisted."""
    return jti in _token_blacklist


def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against a hashed password."""
    return pwd_context.verify(plain_password, hashed_password)


def validate_password_strength(password: str) -> bool:
    """
    Validate password strength per D-03.
    Password must be at least 8 characters with both letters and digits.
    """
    if len(password) < 8:
        return False

    has_letter = any(c.isalpha() for c in password)
    has_digit = any(c.isdigit() for c in password)

    return has_letter and has_digit


def create_access_token(user_id: int) -> tuple[str, str]:
    """
    Create a JWT access token.
    Returns (token, jti) tuple.
    """
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    jti = str(uuid4())

    payload = {
        "sub": str(user_id),
        "exp": expire,
        "iat": now,
        "jti": jti,
        "type": "access",
    }

    token = jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )

    return token, jti


def create_refresh_token(user_id: int) -> tuple[str, str]:
    """
    Create a JWT refresh token.
    Returns (token, jti) tuple.
    """
    now = datetime.now(timezone.utc)
    expire = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    jti = str(uuid4())

    payload = {
        "sub": str(user_id),
        "exp": expire,
        "iat": now,
        "jti": jti,
        "type": "refresh",
    }

    token = jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )

    return token, jti


def create_token_pair(user_id: int) -> TokenPair:
    """Create access and refresh token pair."""
    access_token, _ = create_access_token(user_id)
    refresh_token, _ = create_refresh_token(user_id)

    return TokenPair(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
    )


def decode_token(token: str) -> dict | None:
    """
    Decode and validate a JWT token.
    Returns payload dict if valid, None if invalid or expired.
    """
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        return payload
    except (JWTError, ExpiredSignatureError):
        return None


def create_password_reset_token(user_id: int) -> str:
    """
    Create a password reset token.
    Per D-11: Valid for 5 minutes.
    """
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=5)  # D-11: 5 minutes
    jti = str(uuid4())

    payload = {
        "sub": str(user_id),
        "exp": expire,
        "iat": now,
        "jti": jti,
        "type": "password_reset",
    }

    return jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )


async def check_account_locked(user) -> bool:
    """
    Check if account is locked due to failed login attempts.
    Per D-08: Account locked for 15 minutes after 5 failures.
    """
    now = datetime.utcnow()
    if user.locked_until and user.locked_until > now:
        return True
    # If lockout expired, reset counter
    if user.locked_until and user.locked_until <= now:
        user.failed_login_attempts = 0
        user.locked_until = None
    return False


async def handle_failed_login(user, db: AsyncSession) -> None:
    """
    Handle failed login attempt.
    Per D-08: Lock account after 5 failures for 15 minutes.
    """
    user.failed_login_attempts += 1
    if user.failed_login_attempts >= 5:  # D-08
        user.locked_until = datetime.utcnow() + timedelta(minutes=15)
    await db.commit()


async def handle_successful_login(user, db: AsyncSession) -> None:
    """Reset failed login attempts on successful login."""
    user.failed_login_attempts = 0
    user.locked_until = None
    await db.commit()
