"""Time-triggered capsule unlock service.

Per D-04: APScheduler cron checks expired capsules every minute.
Per D-05: Queries published capsules with unlock_type=time and unlock_at <= now.
Per D-06: Updates status to unlocked and increments unlocks_count.
Per D-07: Supports past-time capsules (immediate unlock on next cron).
Per D-17: Collects creator and bookmarkers as notification targets.
Per D-18: Sends push notifications after unlock.
Per D-19: Notification contains title + hint only, never full content.
Per D-20: Push failures are logged only, never block business logic.
"""

import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.bookmark import Bookmark
from app.models.capsule import Capsule, CapsuleStatus, UnlockType
from app.services.push import get_push_service

logger = logging.getLogger(__name__)


async def time_unlock_check(db: AsyncSession) -> dict:
    """Check for expired time-triggered capsules and unlock them.

    Queries all published capsules with unlock_type=time where
    unlock_at <= now, updates their status to unlocked, increments
    unlocks_count, and sends push notifications to creators and
    bookmarkers.

    Returns:
        Dict with unlocked_count, notifications_sent, and errors list.
    """
    now = datetime.now(timezone.utc)
    errors: list[str] = []
    notifications_sent = 0

    # Per D-05: query published + time-triggered + expired + not deleted
    stmt = (
        select(Capsule)
        .where(
            Capsule.status == CapsuleStatus.published,
            Capsule.unlock_type == UnlockType.time,
            Capsule.unlock_at <= now,
            Capsule.is_deleted.is_(False),
        )
        .order_by(Capsule.unlock_at)
    )
    result = await db.execute(stmt)
    capsules = list(result.scalars().all())

    if not capsules:
        return {"unlocked_count": 0, "notifications_sent": 0, "errors": []}

    unlock_service = get_push_service()

    for capsule in capsules:
        # Per D-06: update status and increment counter
        capsule.status = CapsuleStatus.unlocked
        capsule.unlocks_count += 1

        # Per D-17: collect notification targets
        user_ids: set[int] = set()
        if capsule.creator_id is not None:
            user_ids.add(capsule.creator_id)

        # Query bookmarkers
        bm_stmt = select(Bookmark.user_id).where(
            Bookmark.capsule_id == capsule.id
        )
        bm_result = await db.execute(bm_stmt)
        for bm_uid in bm_result.scalars().all():
            user_ids.add(bm_uid)

        # Per D-18, D-19: send push notification
        # Content only includes title + hint, never full capsule content
        if user_ids:
            try:
                push_result = await unlock_service.send_notification(
                    db=db,
                    user_ids=list(user_ids),
                    title="时光胶囊解锁了",
                    content=f"你埋下的时光胶囊'{capsule.title}'已解锁",
                    extra={"capsule_id": capsule.id, "type": "unlock"},
                )
                notifications_sent += push_result.get("sent_count", 0)
            except Exception as e:
                # Per D-20: push failure only logs, never blocks
                error_msg = f"Capsule {capsule.id} push failed: {e}"
                logger.error(error_msg, exc_info=True)
                errors.append(error_msg)

    # Commit all status updates
    await db.commit()

    logger.info(
        "Time unlock check completed: %d unlocked, %d notifications, %d errors",
        len(capsules),
        notifications_sent,
        len(errors),
    )

    return {
        "unlocked_count": len(capsules),
        "notifications_sent": notifications_sent,
        "errors": errors,
    }
