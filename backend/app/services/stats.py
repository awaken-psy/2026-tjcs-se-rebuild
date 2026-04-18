"""Statistics business logic service with view count debounce.

Per D-20: Debounce prevents double-counting from rapid refreshes.
Per D-21: Likes and unlocks update immediately.
Per D-22: View count uses 1-minute debounce per user.
Per D-23: Daily active users tracked via updated_at proxy.
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.capsule import Capsule, CapsuleStatus
from app.models.capsule_view import CapsuleView
from app.models.user import User
from app.schemas.stats import CapsuleStats


# Debounce window: 1 minute per D-22
DEBOUNCE_WINDOW = timedelta(minutes=1)


async def record_view(
    db: AsyncSession,
    user_id: int,
    capsule_id: int,
) -> bool:
    """
    Record a view with debounce. Per D-20, D-22.

    Returns True if view was counted, False if debounced.
    """
    now = datetime.now(timezone.utc)

    # Check if user viewed this capsule recently (within debounce window)
    cutoff = now - DEBOUNCE_WINDOW
    result = await db.execute(
        select(CapsuleView.viewed_at)
        .where(CapsuleView.user_id == user_id)
        .where(CapsuleView.capsule_id == capsule_id)
        .where(CapsuleView.viewed_at >= cutoff)
    )
    recent_view = result.scalar_one_or_none()

    if recent_view is not None:
        # Within debounce window - do not count
        return False

    # Upsert capsule_view record using database-agnostic pattern
    # Check if view record exists for this user+capsule
    existing = await db.execute(
        select(CapsuleView).where(
            CapsuleView.user_id == user_id,
            CapsuleView.capsule_id == capsule_id,
        )
    )
    view_record = existing.scalar_one_or_none()

    if view_record is not None:
        # Update existing record's viewed_at
        view_record.viewed_at = now
    else:
        # Insert new record
        view_record = CapsuleView(
            user_id=user_id,
            capsule_id=capsule_id,
            viewed_at=now,
        )
        db.add(view_record)

    # Explicitly stage CapsuleView changes before incrementing views_count
    await db.flush()

    # Increment views_count on capsule
    await db.execute(
        update(Capsule)
        .where(Capsule.id == capsule_id)
        .values(views_count=Capsule.views_count + 1)
    )
    await db.commit()

    return True


async def increment_likes(
    db: AsyncSession,
    capsule_id: int,
) -> None:
    """Increment likes_count immediately. Per D-21."""
    await db.execute(
        update(Capsule)
        .where(Capsule.id == capsule_id)
        .values(likes_count=Capsule.likes_count + 1)
    )
    await db.commit()


async def decrement_likes(
    db: AsyncSession,
    capsule_id: int,
) -> None:
    """Decrement likes_count (when user unlikes). Guard against negative values."""
    # Check current count before decrementing
    result = await db.execute(
        select(Capsule.likes_count).where(Capsule.id == capsule_id)
    )
    current = result.scalar_one_or_none()
    if current is None or current <= 0:
        return  # Guard: don't decrement below zero

    await db.execute(
        update(Capsule)
        .where(Capsule.id == capsule_id)
        .values(likes_count=Capsule.likes_count - 1)
    )
    await db.commit()


async def increment_unlocks(
    db: AsyncSession,
    capsule_id: int,
) -> None:
    """Increment unlocks_count immediately. Per D-21."""
    await db.execute(
        update(Capsule)
        .where(Capsule.id == capsule_id)
        .values(unlocks_count=Capsule.unlocks_count + 1)
    )
    await db.commit()


async def get_capsule_stats(
    db: AsyncSession,
    capsule_id: int,
) -> CapsuleStats | None:
    """Get statistics for a single capsule."""
    result = await db.execute(
        select(
            Capsule.views_count,
            Capsule.likes_count,
            Capsule.unlocks_count,
        ).where(Capsule.id == capsule_id)
    )
    row = result.one_or_none()
    if row is None:
        return None

    # Get last viewed_at
    view_result = await db.execute(
        select(CapsuleView.viewed_at)
        .where(CapsuleView.capsule_id == capsule_id)
        .order_by(CapsuleView.viewed_at.desc())
        .limit(1)
    )
    last_viewed = view_result.scalar_one_or_none()

    return CapsuleStats(
        capsule_id=capsule_id,
        title="",  # Will be filled from capsule model
        views_count=row.views_count,
        likes_count=row.likes_count,
        unlocks_count=row.unlocks_count,
        last_viewed_at=last_viewed,
    )


async def get_user_capsules_stats(
    db: AsyncSession,
    user_id: int,
) -> tuple[list[CapsuleStats], int]:
    """Get statistics for all capsules belonging to a user.

    Returns:
        tuple: (list of CapsuleStats, total count)
    """
    from sqlalchemy import func

    # Query all capsules for the user (excluding deleted)
    result = await db.execute(
        select(Capsule).where(
            Capsule.creator_id == user_id,
            Capsule.is_deleted == False
        )
    )
    capsules = list(result.scalars().all())

    stats_list = []
    for capsule in capsules:
        # Get last viewed_at for this capsule
        view_result = await db.execute(
            select(CapsuleView.viewed_at)
            .where(CapsuleView.capsule_id == capsule.id)
            .order_by(CapsuleView.viewed_at.desc())
            .limit(1)
        )
        last_viewed = view_result.scalar_one_or_none()

        stats_list.append(
            CapsuleStats(
                capsule_id=capsule.id,
                title=capsule.title,
                content=capsule.content,
                views_count=capsule.views_count,
                likes_count=capsule.likes_count,
                unlocks_count=capsule.unlocks_count,
                last_viewed_at=last_viewed,
            )
        )

    return stats_list, len(stats_list)


async def get_system_stats(db: AsyncSession) -> dict:
    """
    Get dashboard statistics per D-21, D-22, D-23.

    Returns:
        dict: System statistics with total_users, total_capsules,
              daily_active_users, daily_unlock_events.
    """
    today = datetime.now(timezone.utc).date()

    # Total users
    total_users = (await db.execute(select(func.count(User.id)))).scalar() or 0

    # Total capsules (non-deleted)
    total_capsules = (await db.execute(
        select(func.count(Capsule.id)).where(Capsule.is_deleted == False)
    )).scalar() or 0

    # Daily active users (users with updated_at today)
    # Per D-23: "users with login behavior today"
    # Using updated_at as proxy for MVP
    daily_active_users = (await db.execute(
        select(func.count(User.id)).where(
            func.date(User.updated_at) == today
        )
    )).scalar() or 0

    # Daily unlock events (capsules unlocked today)
    daily_unlock_events = (await db.execute(
        select(func.count(Capsule.id)).where(
            Capsule.status == CapsuleStatus.unlocked,
            func.date(Capsule.updated_at) == today
        )
    )).scalar() or 0

    return {
        "total_users": total_users,
        "total_capsules": total_capsules,
        "daily_active_users": daily_active_users,
        "daily_unlock_events": daily_unlock_events,
    }
