---
phase: 03-capsule-core
plan: 04
subsystem: database
tags: [sqlalchemy, sqlite, postgresql, upsert, gap-closure]

# Dependency graph
requires:
  - phase: 03-capsule-core
    provides: stats service with record_view, CapsuleView model
provides:
  - Database-agnostic upsert pattern for CapsuleView in record_view()
affects: [03-capsule-core, 04-media-upload]

# Tech tracking
tech-stack:
  added: []
  patterns: [SELECT-INSERT-or-UPDATE upsert pattern replacing pg_insert]

key-files:
  created: []
  modified:
    - backend/app/services/stats.py

key-decisions:
  - "Use SELECT-then-INSERT-or-UPDATE pattern instead of PostgreSQL-specific ON CONFLICT for database portability"
  - "Add explicit db.flush() before views_count increment to stage CapsuleView changes deterministically"

patterns-established:
  - "Database-agnostic upsert: SELECT for existing record, then UPDATE or INSERT as appropriate"
  - "Explicit flush() before dependent operations to ensure correct staging order"

requirements-completed: []

# Metrics
duration: 4min
completed: 2026-04-13
---

# Phase 3 Plan 4: CR-01 Fix Summary

**Replace PostgreSQL-specific pg_insert with SQLite-compatible SELECT-INSERT-or-UPDATE upsert pattern in record_view()**

## Performance

- **Duration:** 4 min
- **Started:** 2026-04-13T14:59:57Z
- **Completed:** 2026-04-13T15:04:02Z
- **Tasks:** 1
- **Files modified:** 1

## Accomplishments
- Removed `from sqlalchemy.dialects.postgresql import insert as pg_insert` import
- Replaced `pg_insert(...).on_conflict_do_update(...)` with database-agnostic SELECT-INSERT-or-UPDATE pattern
- Added explicit `await db.flush()` to stage CapsuleView changes before incrementing views_count
- Code now works on both PostgreSQL (with PostGIS) and SQLite (dev environment)

## Task Commits

Each task was committed atomically:

1. **Task 1: Fix CR-01: Replace pg_insert with SQLite-compatible upsert in record_view()** - `5541715` (fix)

## Files Created/Modified
- `backend/app/services/stats.py` - Replaced PostgreSQL-specific upsert with database-agnostic SELECT-INSERT-or-UPDATE pattern; added explicit flush()

## Decisions Made
- Used SELECT-then-INSERT-or-UPDATE instead of PostgreSQL's ON CONFLICT to ensure the service works with both PostgreSQL (production) and SQLite (development/testing)
- Added explicit `await db.flush()` before the views_count increment to ensure CapsuleView changes are staged in the correct order, making the flow clearer than relying on implicit dirty tracking

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- stats.py is now database-agnostic and compatible with both PostgreSQL and SQLite
- Remaining CR-02 fix is addressed in plan 03-05
- No blockers for subsequent plans

---
*Phase: 03-capsule-core*
*Completed: 2026-04-13*
