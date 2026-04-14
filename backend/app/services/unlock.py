"""Time-triggered unlock service for capsules.

Per D-04: APScheduler cron checks expired capsules every minute.
Per D-05, D-06: Batch query published time capsules with unlock_at <= now.
Per D-07: Update status to unlocked and trigger push notifications.
Per D-17: Notify both creator and bookmarkers.
Per D-18, D-19: Push title + hint text, immediate delivery.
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
    """Check and unlock time-triggered capsules.

    Per D-04: Called by APScheduler every minute.
    Per D-05, D-06: Finds all published time capsules with unlock_at <= now.
    Per D-07: Updates status and sends notifications.

    Args:
        db: Database session.

    Returns:
        Dict with unlocked_count, notifications_sent, and errors.
    """
    now = datetime.now(timezone.utc)

    # Query condition per D-05, D-06:
    # status = published, unlock_type = time, unlock_at <= now, is_deleted = False
    query = select(Capsule).where(
        Capsule.status == CapsuleStatus.published,
        Capsule.unlock_type == UnlockType.time,
        Capsule.unlock_at <= now,
        Capsule.is_deleted == False,
    )
    result = await db.execute(query)
    capsules_to_unlock = list(result.scalars().all())

    stats = {
        "unlocked_count": 0,
        "notifications_sent": 0,
        "errors": [],
    }

    if not capsules_to_unlock:
        return stats

    push_service = get_push_service()

    for capsule in capsules_to_unlock:
        try:
            # Update status to unlocked
            capsule.status = CapsuleStatus.unlocked
            capsule.unlocks_count += 1

            # Collect notification targets per D-17
            user_ids = set()

            # Add creator
            if capsule.creator_id:
                user_ids.add(capsule.creator_id)

            # Add bookmarkers
            bookmark_query = select(Bookmark.user_id).where(
                Bookmark.capsule_id == capsule.id
            )
            bookmark_result = await db.execute(bookmark_query)
            bookmark_user_ids = bookmark_result.scalars().all()
            for uid in bookmark_user_ids:
                user_ids.add(uid)

            # Send push notifications per D-18, D-19
            if user_ids:
                # Determine notification content based on relationship
                # Per D-19: Title + hint text, never full capsule content
                title = "时光胶囊解锁了"
                if capsule.creator_id and len(user_ids) == 1:
                    # Only creator
                    content = f"你埋下的时光胶囊'{capsule.title}'解锁了"
                else:
                    # Multiple people (creator + bookmarkers)
                    content = f"时光胶囊'{capsule.title}'解锁了"

                extra = {
                    "capsule_id": capsule.id,
                    "type": "unlock",
                }

                # Per D-20: Push failures logged only, never raise
                try:
                    push_result = await push_service.send_notification(
                        db=db,
                        user_ids=list(user_ids),
                        title=title,
                        content=content,
                        extra=extra,
                    )
                    if push_result.get("success"):
                        stats["notifications_sent"] += push_result.get("sent_count", 0)
                    else:
                        error_msg = push_result.get("error", "Unknown push error")
                        logger.warning(
                            "Push failed for capsule %d: %s",
                            capsule.id,
                            error_msg,
                        )
                        stats["errors"].append(
                            f"Capsule {capsule.id} push: {error_msg}"
                        )
                except Exception as e:
                    # Per D-20: Never let push errors block business logic
                    logger.error(
                        "Push exception for capsule %d: %s",
                        capsule.id,
                        e,
                        exc_info=True,
                    )
                    stats["errors"].append(f"Capsule {capsule.id} push: {str(e)}")

            stats["unlocked_count"] += 1

        except Exception as e:
            logger.error(
                "Error processing capsule %d: %s",
                capsule.id,
                e,
                exc_info=True,
            )
            stats["errors"].append(f"Capsule {capsule.id}: {str(e)}")

    # Commit all updates
    try:
        await db.commit()
    except Exception as e:
        logger.error("Failed to commit unlock updates: %s", e, exc_info=True)
        stats["errors"].append(f"Commit failed: {str(e)}")
        await db.rollback()

    return stats