---
phase: 05-unlock-push
reviewed: 2026-04-14T12:00:00Z
depth: standard
files_reviewed: 7
files_reviewed_list:
  - backend/app/api/v1/bookmarks.py
  - backend/app/api/v1/checkin.py
  - backend/app/api/v1/router.py
  - backend/app/main.py
  - backend/app/schemas/unlock.py
  - backend/app/services/unlock.py
  - backend/tests/test_bookmarks.py
findings:
  critical: 0
  warning: 2
  info: 2
  total: 4
status: issues_found
---

# Phase 5: Code Review Report

**Reviewed:** 2026-04-14T12:00:00Z
**Depth:** standard
**Files Reviewed:** 7
**Status:** issues_found

## Summary

Reviewed 7 files implementing bookmark endpoints, location check-in, batch unlock, and time-triggered unlock functionality. The code generally follows good practices with proper error handling, input validation, and authentication. However, two logic issues were identified:

1. **Incorrect notification logic** in batch unlock: Users receive notifications about all unlocked capsules instead of only capsules they bookmarked or created.
2. **In-memory rate limiting** won't work correctly with multiple worker processes.

## Warnings

### WR-01: Incorrect notification targeting in `_send_unlock_notifications`

**File:** `backend/app/api/v1/checkin.py:271-325`
**Issue:** The function collects `user_ids_to_notify` as a set across ALL unlocked capsules, then sends notifications about EACH capsule to ALL collected users. This causes users to receive notifications about capsules they didn't bookmark or create.

For example, if capsules A and B are unlocked, and User X only bookmarked A, User X would still receive a notification about capsule B because the `user_ids_to_notify` set contains users from both capsules.

**Current logic:**
```python
# Lines 285-302: Collects all users across ALL capsules
user_ids_to_notify: set[int] = set()
for capsule_content in unlocked:
    # ... adds creator and bookmarkers to the set
    
# Lines 307-325: Sends notification about EACH capsule to ALL users
for capsule_content in unlocked:
    await push_service.send_notification(
        db=db,
        user_ids=list(user_ids_to_notify),  # ALL users, not just relevant ones
        ...
    )
```

**Fix:** Move the user collection inside the capsule loop, so each notification is sent only to users relevant to that specific capsule:

```python
async def _send_unlock_notifications(
    db: AsyncSession,
    unlocked: list[UnlockedCapsuleContent],
    current_user_id: int,
) -> None:
    push_service = get_push_service()

    for capsule_content in unlocked:
        user_ids_to_notify: set[int] = set()

        # Notify creator (if not the user who unlocked)
        if (
            capsule_content.creator_id is not None
            and capsule_content.creator_id != current_user_id
        ):
            user_ids_to_notify.add(capsule_content.creator_id)

        # Notify bookmarkers of THIS capsule
        bookmark_stmt = select(Bookmark.user_id).where(
            Bookmark.capsule_id == capsule_content.id,
            Bookmark.user_id != current_user_id,
        )
        bookmark_result = await db.execute(bookmark_stmt)
        bookmark_user_ids = list(bookmark_result.scalars().all())
        user_ids_to_notify.update(bookmark_user_ids)

        if not user_ids_to_notify:
            continue

        title = f"胶囊解锁: {capsule_content.title}"
        content = "你埋下的时光胶囊解锁了"

        try:
            await push_service.send_notification(
                db=db,
                user_ids=list(user_ids_to_notify),
                title=title,
                content=content,
                extra={"capsule_id": capsule_content.id, "type": "unlock"},
            )
        except Exception:
            logger.exception(
                "Failed to send unlock notification for capsule %d",
                capsule_content.id,
            )
```

### WR-02: In-memory rate limiting doesn't work with multiple workers

**File:** `backend/app/api/v1/checkin.py:39-64`
**Issue:** The `_checkin_last_time` dict is stored in module-level memory. If the application runs with multiple worker processes (e.g., via Gunicorn), each worker has its own memory space, allowing users to bypass the 30-second rate limit by hitting different workers.

**Fix:** For production deployment, consider using Redis-based rate limiting. For now, document this limitation. The existing `RateLimiter` class (if it uses Redis) should be reused instead of this in-memory implementation:

```python
# Option 1: Document limitation with a comment
# NOTE: This in-memory rate limiter only works for single-worker deployment.
# For multi-worker production, replace with Redis-based RateLimiter.

# Option 2: Use existing RateLimiter if available
from app.services.rate_limiter import RateLimiter

rate_limiter = RateLimiter(prefix="checkin", limit=1, period=30)

@router.post("/checkin", response_model=CheckinResponse)
async def checkin(...):
    await rate_limiter.check(current_user.id)
    ...
```

## Info

### IN-01: Import statement inside function body

**File:** `backend/app/api/v1/bookmarks.py:115-116`
**Issue:** `from sqlalchemy import func` is imported inside the `list_bookmarks` function. PEP 8 recommends all imports at the top of the file.

**Fix:** Move the import to the top of the file:

```python
# At top of file (line 4 area)
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
```

### IN-02: Unbounded growth of rate limit dictionary

**File:** `backend/app/api/v1/checkin.py:39`
**Issue:** The `_checkin_last_time` dictionary grows unbounded as users check in. Old entries are never removed, potentially causing memory issues over time.

**Fix:** Consider adding periodic cleanup or using a TTL-based cache:

```python
from datetime import timedelta

# Clean up entries older than 5 minutes
def _cleanup_old_entries():
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=5)
    for user_id, last_time in list(_checkin_last_time.items()):
        if last_time < cutoff:
            del _checkin_last_time[user_id]
```

---

**Reviewed:** 2026-04-14T12:00:00Z
**Reviewer:** Claude (gsd-code-reviewer)
**Depth:** standard
