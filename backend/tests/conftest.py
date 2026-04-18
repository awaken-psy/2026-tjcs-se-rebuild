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
from app.models.media_ref import MediaRef
from app.models.friendship import Friendship, FriendshipStatus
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
    # First request email verification code
    await client.post("/api/v1/auth/email-code", json={"email": test_user_data["email"]})

    # Then register with verification code
    register_data = {
        "email": test_user_data["email"],
        "verification_code": "1234",  # MockEmailService returns this
        "password": test_user_data["password"],
        "display_name": test_user_data["display_name"]
    }
    response = await client.post("/api/v1/auth/register/email", json=register_data)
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


# Friends-only media test fixtures for Phase 9


@pytest.fixture
def mock_object_stat():
    """Mock MinIO object stat response."""
    from unittest.mock import Mock
    stat = Mock()
    stat.size = 1024
    stat.content_type = "image/jpeg"
    stat.last_modified = datetime.now()
    return stat


@pytest.fixture
async def friends_only_capsule_with_media(
    auth_client: AsyncClient,
    second_auth_client: AsyncClient,
) -> tuple[int, int, int]:
    """Create a friends-only capsule with media and established friendship.

    Returns: (capsule_id, media_id, friend_id)
    """
    from sqlalchemy.orm import selectinload

    async with AsyncSession(engine) as db:
        # Get user IDs
        me_resp = await auth_client.get("/api/v1/users/me")
        user_id = me_resp.json()["id"]
        friend_resp = await second_auth_client.get("/api/v1/users/me")
        friend_id = friend_resp.json()["id"]

        # Load users with all relationships
        result = await db.execute(
            select(User).options(selectinload(User.capsules)).where(User.id == user_id)
        )
        user = result.scalar_one()

        result = await db.execute(
            select(User).options(selectinload(User.capsules)).where(User.id == friend_id)
        )
        friend = result.scalar_one()

        # Create friends-only capsule
        from geoalchemy2 import WKTElement
        capsule = Capsule(
            title="Friends Only Capsule",
            content="Secret content for friends",
            location=WKTElement("POINT(121.2147 31.2844)", srid=4326),
            visibility=Visibility.friends,
            status=CapsuleStatus.published,
            unlock_type=UnlockType.none,
            creator_id=user_id,
        )
        db.add(capsule)
        await db.commit()
        await db.refresh(capsule)

        # Create media record
        media = MediaRef(
            object_key=f"capsules/{capsule.id}/test.jpg",
            content_type="image/jpeg",
            size=1024,
            capsule_id=capsule.id,
        )
        db.add(media)
        await db.flush()  # Flush to get the ID before commit
        media_id = media.id  # Capture the ID before commit
        await db.commit()
        await db.refresh(media)

        # Establish friendship (friend sends request, user accepts)
        friendship = Friendship(
            requester_id=friend_id,
            accepter_id=user_id,
            status=FriendshipStatus.accepted,
        )
        db.add(friendship)
        await db.commit()
        await db.refresh(friendship)

        return capsule.id, media_id, friend_id


@pytest.fixture
async def pending_friendship_capsule_with_media(
    auth_client: AsyncClient,
    second_auth_client: AsyncClient,
) -> tuple[int, int, int]:
    """Create a friends-only capsule with media and pending friendship.

    Returns: (capsule_id, media_id, friend_id)
    """
    from sqlalchemy.orm import selectinload

    async with AsyncSession(engine) as db:
        # Get user IDs
        me_resp = await auth_client.get("/api/v1/users/me")
        user_id = me_resp.json()["id"]
        friend_resp = await second_auth_client.get("/api/v1/users/me")
        friend_id = friend_resp.json()["id"]

        # Load users with all relationships
        result = await db.execute(
            select(User).options(selectinload(User.capsules)).where(User.id == user_id)
        )
        user = result.scalar_one()

        result = await db.execute(
            select(User).options(selectinload(User.capsules)).where(User.id == friend_id)
        )
        friend = result.scalar_one()

        # Create friends-only capsule
        from geoalchemy2 import WKTElement
        capsule = Capsule(
            title="Friends Only Capsule",
            content="Secret content for friends",
            location=WKTElement("POINT(121.2147 31.2844)", srid=4326),
            visibility=Visibility.friends,
            status=CapsuleStatus.published,
            unlock_type=UnlockType.none,
            creator_id=user_id,
        )
        db.add(capsule)
        await db.commit()
        await db.refresh(capsule)

        # Create media record
        media = MediaRef(
            object_key=f"capsules/{capsule.id}/test.jpg",
            content_type="image/jpeg",
            size=1024,
            capsule_id=capsule.id,
        )
        db.add(media)
        await db.flush()  # Flush to get the ID before commit
        media_id = media.id  # Capture the ID before commit
        await db.commit()
        await db.refresh(media)

        # Create pending friendship (friend sent request, user hasn't accepted)
        friendship = Friendship(
            requester_id=friend_id,
            accepter_id=user_id,
            status=FriendshipStatus.pending,
        )
        db.add(friendship)
        await db.commit()
        await db.refresh(friendship)

        return capsule.id, media_id, friend_id
