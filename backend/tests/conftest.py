import asyncio
import sys
from collections.abc import AsyncGenerator
from datetime import datetime, timedelta, timezone

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import engine
from app.main import app
from app.models.capsule import Capsule, CapsuleStatus, UnlockType, Visibility
from app.models.user import User, UserRole
from app.services.auth import _token_blacklist
from app.services.sms import _sms_service_instance

# Set Windows event loop policy for asyncio + asyncpg compatibility
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


async def _clean_db() -> None:
    """Clean all test tables. Uses raw connection to avoid transaction conflicts."""
    async with engine.connect() as conn:
        # Disable autocommit and run in transaction
        await conn.execute(text("DELETE FROM capsule_views"))
        await conn.execute(text("DELETE FROM friendships"))
        await conn.execute(text("DELETE FROM capsules"))
        await conn.execute(text("DELETE FROM users"))
        await conn.commit()


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Create async client and clean database before each test."""
    # Clean database before test
    await _clean_db()

    # Reset SMS service codes for clean state
    if _sms_service_instance is not None:
        _sms_service_instance._codes.clear()

    # Reset token blacklist for clean state
    _token_blacklist.clear()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    # Clean database after test
    await _clean_db()
    # Dispose engine to release connections after each test
    await engine.dispose()


@pytest.fixture
def test_user_data() -> dict:
    """Test user data for registration."""
    return {
        "email": "test@example.com",
        "password": "testPass123",
        "display_name": "Test User",
    }


@pytest.fixture
def test_phone_data() -> dict:
    """Test phone data for SMS registration."""
    return {
        "phone": "13800138000",
        "verification_code": "123456",
    }


@pytest.fixture
async def registered_user(client: AsyncClient, test_user_data: dict) -> dict:
    """Register a test user and return response data."""
    response = await client.post("/api/v1/auth/register/email", json=test_user_data)
    return {
        "response": response,
        "user_data": test_user_data,
    }


@pytest.fixture
async def auth_client(client: AsyncClient, test_user_data: dict) -> AsyncClient:
    """Register a user and return client with auth cookies set."""
    await client.post("/api/v1/auth/register/email", json=test_user_data)
    return client


@pytest.fixture
async def second_auth_client() -> AsyncGenerator[AsyncClient, None]:
    """Register a second test user and return a SEPARATE client with its own auth cookies.

    This fixture creates a completely independent AsyncClient so that cookie-based
    auth sessions do not collide with the primary auth_client. Use in ownership
    tests where two distinct authenticated users are needed simultaneously.
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # Register second user with this client
        await ac.post(
            "/api/v1/auth/register/email",
            json={"email": "second@example.com", "password": "secondPass123"},
        )
        yield ac


@pytest.fixture
async def admin_client(client: AsyncClient, test_user_data: dict) -> AsyncClient:
    """Register a user, escalate to admin role, and return client with auth cookies."""
    response = await client.post("/api/v1/auth/register/email", json=test_user_data)
    user_data = response.json()

    # Get user from DB and escalate to admin
    async with AsyncSession(engine) as db:
        result = await db.execute(select(User).where(User.id == user_data["id"]))
        user = result.scalar_one_or_none()
        if user:
            user.role = UserRole.admin
            await db.commit()
            await db.refresh(user)

    return client


# Map test fixtures


@pytest.fixture
async def capsule_in_bbox(auth_client: AsyncClient) -> int:
    """Create a published capsule within test bbox."""
    from geoalchemy2 import WKTElement

    async with AsyncSession(engine) as db:
        resp = await auth_client.get("/api/v1/users/me")
        user_id = resp.json()["id"]
        capsule = Capsule(
            title="Test Capsule in Bbox",
            content="Test content",
            location=WKTElement("POINT(121.2147 31.2844)", srid=4326),  # Tongji University Jiading Campus
            visibility=Visibility.public,
            status=CapsuleStatus.published,
            unlock_type=UnlockType.none,
            creator_id=user_id,
        )
        db.add(capsule)
        await db.commit()
        await db.refresh(capsule)
        return capsule.id


@pytest.fixture
async def capsule_with_tags(auth_client: AsyncClient) -> int:
    """Create a capsule with specific tags."""
    import json

    from geoalchemy2 import WKTElement

    async with AsyncSession(engine) as db:
        resp = await auth_client.get("/api/v1/users/me")
        user_id = resp.json()["id"]
        capsule = Capsule(
            title="Capsule with Tags",
            content="Tagged content",
            location=WKTElement("POINT(121.2150 31.2847)", srid=4326),  # Near Tongji University
            tags=json.dumps(["graduation", "memory", "campus"]),
            visibility=Visibility.public,
            status=CapsuleStatus.published,
            unlock_type=UnlockType.none,
            creator_id=user_id,
        )
        db.add(capsule)
        await db.commit()
        await db.refresh(capsule)
        return capsule.id


@pytest.fixture
async def capsule_published(auth_client: AsyncClient) -> int:
    """Create a published capsule."""
    from geoalchemy2 import WKTElement

    async with AsyncSession(engine) as db:
        resp = await auth_client.get("/api/v1/users/me")
        user_id = resp.json()["id"]
        capsule = Capsule(
            title="Published Capsule",
            content="Public content",
            location=WKTElement("POINT(121.2145 31.2840)", srid=4326),  # Near Tongji University
            visibility=Visibility.public,
            status=CapsuleStatus.published,
            unlock_type=UnlockType.none,
            creator_id=user_id,
        )
        db.add(capsule)
        await db.commit()
        await db.refresh(capsule)
        return capsule.id


@pytest.fixture
async def capsule_unlocked(auth_client: AsyncClient) -> int:
    """Create an unlocked capsule."""
    from geoalchemy2 import WKTElement

    async with AsyncSession(engine) as db:
        resp = await auth_client.get("/api/v1/users/me")
        user_id = resp.json()["id"]
        capsule = Capsule(
            title="Unlocked Capsule",
            content="Unlocked content",
            location=WKTElement("POINT(121.2160 31.2860)", srid=4326),  # Near Tongji University
            visibility=Visibility.public,
            status=CapsuleStatus.unlocked,
            unlock_type=UnlockType.time,
            unlock_at=datetime.now(timezone.utc) - timedelta(days=1),
            creator_id=user_id,
        )
        db.add(capsule)
        await db.commit()
        await db.refresh(capsule)
        return capsule.id
