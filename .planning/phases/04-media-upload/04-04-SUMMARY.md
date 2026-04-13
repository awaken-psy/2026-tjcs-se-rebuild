---
phase: 04-media-upload
plan: 04
subsystem: security
tags: [rate-limiting, cleanup, scheduler, apscheduler, maintenance]

# Dependency graph
requires:
  - phase: 04-media-upload
    plan: 02
    provides: Presigned URL endpoints in media.py, avatars.py
  - phase: 04-media-upload
    plan: 03
    provides: Avatar upload flow
provides:
  - In-memory rate limiting for presigned URL endpoints (20/min/user)
  - Daily cleanup task for draft capsules older than 30 days
  - Cascade delete of MinIO files on capsule deletion
  - APScheduler integration for scheduled tasks
affects: []

# Tech tracking
tech-stack:
  added: [apscheduler>=3.10.0]
  patterns: [sliding window rate limiter, lifespan context manager, scheduled cleanup]

key-files:
  created:
    - backend/app/services/rate_limit.py
    - backend/app/services/cleanup.py
    - backend/tests/test_rate_limit.py
    - backend/tests/test_cleanup.py
    - backend/tests/test_media_e2e.py
  modified:
    - backend/app/api/v1/media.py
    - backend/app/api/v1/avatars.py
    - backend/app/services/capsule.py
    - backend/app/main.py
    - backend/pyproject.toml

key-decisions:
  - "D-26: In-memory sliding window rate limiter (20 requests/min per user) instead of slowapi dependency"
  - "D-27: Daily cleanup at 3 AM for draft capsules older than 30 days"
  - "D-28: Cleanup deletes MinIO files + MediaRef records + soft-deletes capsule"
  - "D-06: Cascade delete - soft_delete_capsule calls cleanup_capsule_media for MinIO files"

patterns-established:
  - "Thread-safe rate limiter: threading.Lock with defaultdict storage"
  - "FastAPI lifespan: @asynccontextmanager for startup/shutdown events"
  - "APScheduler AsyncIOScheduler with CronTrigger for daily tasks"

requirements-completed: [CAPS-02]

# Metrics
duration: 13min
completed: 2026-04-14
---

# Phase 4 Plan 4: Rate Limiting and Cleanup Summary

**In-memory rate limiting for presigned URL endpoints and daily cleanup task for orphan media files**

## Performance

- **Duration:** 13 min
- **Started:** 2026-04-13T21:32:37Z
- **Completed:** 2026-04-13T21:45:43Z
- **Tasks:** 4
- **Files modified:** 10 (6 created, 4 modified)

## Accomplishments

### Task 1: Rate limiting for presigned URL endpoints

- Created `app/services/rate_limit.py` with thread-safe in-memory sliding window rate limiter
- `check_rate_limit(user_id, limit=20, window=60)` validates requests within window
- `enforce_rate_limit()` raises HTTPException(429) when exceeded
- Applied rate limit to `media.py` presign_upload endpoint
- Applied rate limit to `avatars.py` presign_avatar endpoint
- Added comprehensive unit and integration tests (10 tests)

### Task 2: Cleanup service for orphan media

- Created `app/services/cleanup.py` with two key functions:
  - `cleanup_old_drafts(db, days=30)` finds draft capsules > 30 days, deletes MinIO files + MediaRef + soft-deletes
  - `cleanup_capsule_media(db, capsule_id)` deletes MinIO files for a specific capsule
- Updated `soft_delete_capsule()` in `capsule.py` to call `cleanup_capsule_media` (cascade delete per D-06)
- Added comprehensive tests (11 tests)

### Task 3: Scheduler integration in app startup

- Added APScheduler dependency to `pyproject.toml`
- Implemented FastAPI `lifespan` context manager in `main.py`
- Scheduled daily cleanup job at 3 AM with CronTrigger
- Added MinIO bucket initialization on startup
- Scheduler starts on app startup, shuts down on app termination

### Task 4: E2E verification tests

- Created `tests/test_media_e2e.py` with automated E2E tests:
  - Full presign -> confirm -> list flow
  - Avatar upload flow with User.avatar_url update
  - Rate limiting enforcement (21st request returns 429)
  - Cleanup task handling old draft capsules
  - APScheduler configuration verification

## Deviations from Plan

None - plan executed exactly as written.

## Test Results

- `test_rate_limit.py`: 10 passed
- `test_cleanup.py`: 11 passed
- `test_media_e2e.py`: 6 passed
- Total: 27 new tests, all passing

## Commits

| Commit | Message |
|--------|---------|
| ca820f4 | feat(04-04): add in-memory rate limiting for presigned URL endpoints |
| 7f5fb98 | feat(04-04): add cleanup service for orphan media and old drafts |
| bc8d800 | feat(04-04): integrate cleanup scheduler and MinIO bucket init on startup |
| c903da5 | test(04-04): add E2E verification tests for media upload |

## Security Considerations

- **T-04-11 (DoS - Rate limit bypass):** Mitigated via user-based rate limiting (per user_id)
- **T-04-12 (DoS - Cleanup task failure):** Accepted - cleanup catches exceptions and continues with other items
- **T-04-13 (Info Disclosure - Cleanup logs):** Mitigated - logs don't include sensitive data

## Self-Check: PASSED

All files exist:
- backend/app/services/rate_limit.py (created)
- backend/app/services/cleanup.py (created)
- backend/tests/test_rate_limit.py (created)
- backend/tests/test_cleanup.py (created)
- backend/tests/test_media_e2e.py (created)
- backend/app/api/v1/media.py (modified)
- backend/app/api/v1/avatars.py (modified)
- backend/app/services/capsule.py (modified)
- backend/app/main.py (modified)
- backend/pyproject.toml (modified)

All commits verified:
- ca820f4, 7f5fb98, bc8d800, c903da5 all present in git log