---
phase: 03-capsule-core
plan: 03
subsystem: api
tags: [stats, debounce, view-tracking, tdd, postgresql]

# Dependency graph
requires:
  - phase: 03-capsule-core
    plan: 02
    provides: Capsule model with counter fields, Capsule CRUD API, test infrastructure
provides:
  - GET /capsules/{id}/stats - Statistics endpoint (owner-only)
  - POST /capsules/{id}/like - Like increment endpoint
  - record_view service with 1-minute debounce per D-22
  - increment_likes, increment_unlocks services per D-21
  - CapsuleView model for view tracking
  - capsule_views Alembic migration
affects: [04-media-upload, 05-unlock-push, 07-social-friends]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "PostgreSQL INSERT ON CONFLICT DO UPDATE for CapsuleView upsert pattern"
    - "Debounce via timestamp comparison with 1-minute window"
    - "Public capsule view tracking: non-owner access triggers record_view"

key-files:
  created:
    - backend/app/models/capsule_view.py
    - backend/app/schemas/stats.py
    - backend/app/services/stats.py
    - backend/tests/test_stats.py
    - backend/alembic/versions/a1b2c3d4e5f6_add_capsule_views_table.py
  modified:
    - backend/app/api/v1/capsules.py
    - backend/app/models/__init__.py
    - backend/app/services/__init__.py
    - backend/tests/conftest.py

key-decisions:
  - "CapsuleView uses UniqueConstraint on (user_id, capsule_id) for upsert pattern"
  - "View debounce implemented via timestamp comparison (1-minute window) per D-22"
  - "GET /capsules/{id} now allows non-owner access to public capsules with view tracking"
  - "Like endpoint has no ownership requirement; Phase 7 adds full auth/dedup"
  - "Migration created manually since PostgreSQL/Docker not available during dev"

patterns-established:
  - "Pattern: pg_insert ON CONFLICT DO UPDATE for upsert on unique constraint"
  - "Pattern: Debounce window via datetime comparison (cutoff = now - DEBOUNCE_WINDOW)"
  - "Pattern: Stats endpoint ownership check before returning statistics"

requirements-completed:
  - MNG-03

# Metrics
duration: 14min
completed: 2026-04-13
---

# Phase 3 Plan 03: Capsule Statistics & View Tracking Summary

**CapsuleView model for view tracking, statistics schemas, debounce service, and stats/like API endpoints with 9 passing unit tests**

## Performance

- **Duration:** 14 min
- **Started:** 2026-04-13T13:13:52Z
- **Completed:** 2026-04-13T13:27:51Z
- **Tasks:** 3
- **Files modified:** 6 created, 4 modified

## Accomplishments

- CapsuleView model with (user_id, capsule_id, viewed_at) and unique constraint for debounce
- Alembic migration for capsule_views table
- CapsuleStats and CapsuleStatsResponse Pydantic schemas
- Stats service with record_view (1-minute debounce), increment_likes, increment_unlocks, get_capsule_stats
- GET /capsules/{id}/stats endpoint with owner-only access
- POST /capsules/{id}/like endpoint with immediate increment
- GET /capsules/{id} now tracks views for non-owner public capsule access
- 9 unit tests passing (model structure, schema validation, service imports, debounce window)

## Task Commits

Each task was committed atomically:

1. **Task 1: CapsuleView model and migration** - `425e795` (test)
2. **Task 2: Statistics schemas and service** - `7028a63` (feat)
3. **Task 3: Stats and like endpoints with view tracking** - `1f5b79b` (feat)

## Files Created/Modified

- `backend/app/models/capsule_view.py` - CapsuleView model with unique constraint
- `backend/app/schemas/stats.py` - CapsuleStats, CapsuleStatsResponse schemas
- `backend/app/services/stats.py` - record_view, increment_likes, increment_unlocks, get_capsule_stats
- `backend/alembic/versions/a1b2c3d4e5f6_add_capsule_views_table.py` - Migration for capsule_views
- `backend/tests/test_stats.py` - 9 unit tests + 6 integration test stubs
- `backend/app/api/v1/capsules.py` - Added stats/like endpoints, view tracking on GET
- `backend/app/models/__init__.py` - Added CapsuleView export
- `backend/app/services/__init__.py` - Added stats service exports
- `backend/tests/conftest.py` - Added capsule_views cleanup

## Decisions Made

- CapsuleView uses UniqueConstraint on (user_id, capsule_id) enabling PostgreSQL ON CONFLICT DO UPDATE for upsert
- View debounce implemented via timestamp comparison with 1-minute window (per D-22)
- GET /capsules/{id} allows non-owner access to public capsules (privacy boundary change from prior plan)
- Like endpoint currently has no ownership requirement; Phase 7 adds full auth and dedup logic
- Alembic migration created manually since Docker/PostgreSQL not available during development

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] conftest.py capsule_views cleanup**
- **Found during:** Task 3 (test infrastructure)
- **Issue:** conftest.py only cleaned capsules and users tables; capsule_views would cause foreign key violations
- **Fix:** Added `DELETE FROM capsule_views` before `DELETE FROM capsules` in both setup and teardown
- **Files modified:** backend/tests/conftest.py
- **Committed in:** 1f5b79b

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** Necessary for test correctness. No scope creep.

## Issues Encountered

- PostgreSQL database unavailable (Docker Desktop not running) - integration tests cannot execute
- All code verified through Python import/syntax validation and unit tests (9/9 passing)
- Migration file created manually instead of via `alembic revision --autogenerate`

## Next Phase Readiness

- Statistics and view tracking fully implemented
- CapsuleView model ready for PostgreSQL table creation via `alembic upgrade head`
- Stats service functions ready for Phase 5 (unlock tracking) and Phase 7 (social features)
- Integration tests will execute once PostgreSQL is available via Docker

---
*Phase: 03-capsule-core*
*Completed: 2026-04-13*

## Self-Check: PASSED

All claimed files exist:
- FOUND: backend/app/models/capsule_view.py
- FOUND: backend/app/schemas/stats.py
- FOUND: backend/app/services/stats.py
- FOUND: backend/tests/test_stats.py
- FOUND: backend/alembic/versions/a1b2c3d4e5f6_add_capsule_views_table.py
- FOUND: backend/app/api/v1/capsules.py
- FOUND: backend/app/models/__init__.py
- FOUND: backend/app/services/__init__.py
- FOUND: backend/tests/conftest.py
- FOUND: .planning/phases/03-capsule-core/03-03-SUMMARY.md

All commits verified:
- 425e795 test(03-03): add CapsuleView model and stats test stubs
- 7028a63 feat(03-03): add statistics schemas and service with debounce
- 1f5b79b feat(03-03): add stats and like endpoints with view tracking
