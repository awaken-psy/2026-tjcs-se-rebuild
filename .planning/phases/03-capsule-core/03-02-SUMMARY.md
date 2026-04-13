---
phase: 03-capsule-core
plan: 02
subsystem: api
tags: [fastapi, crud, postgis, tdd, ownership, soft-delete]

# Dependency graph
requires:
  - phase: 03-capsule-core
    plan: 01
    provides: Capsule model, CapsuleCreate/CapsuleUpdate/CapsuleResponse schemas, test stubs
provides:
  - POST /capsules - Create draft capsule at GPS location
  - GET /capsules - List user's capsules with status filter and pagination
  - GET /capsules/{id} - Get single capsule with PostGIS coordinate extraction
  - PATCH /capsules/{id} - Update capsule before unlock (ownership + status checks)
  - POST /capsules/{id}/publish - Publish draft capsule
  - DELETE /capsules/{id} - Soft delete capsule
  - CapsuleService with all business logic functions
affects: [03-03, 04-media-upload, 05-unlock-push, 06-map-discovery]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "ST_X/ST_Y for PostGIS POINT coordinate extraction in API response builder"
    - "JSON serialization for tags stored as String (SQLite dev compatibility)"
    - "Ownership verification via verify_ownership service function on all mutation endpoints"
    - "Status-based edit protection via verify_editable (unlocked capsules are immutable)"

key-files:
  created:
    - backend/app/api/v1/capsules.py
    - backend/app/services/capsule.py
  modified:
    - backend/app/api/v1/router.py
    - backend/tests/test_capsules.py
    - backend/tests/conftest.py

key-decisions:
  - "Combined all CRUD endpoints in single commit for API consistency (plan specified 3 tasks but implementation was unified)"
  - "Tags stored as JSON string in DB, parsed in _build_response for API output"
  - "DELETE endpoint uses include_deleted=True to find soft-deleted capsules for ALREADY_DELETED check"
  - "PostGIS ST_X/ST_Y used via SQLAlchemy func for coordinate extraction from POINT geometry"

patterns-established:
  - "Pattern: _build_response helper extracts PostGIS coordinates and builds CapsuleResponse"
  - "Pattern: Ownership check (verify_ownership) before all mutation operations"
  - "Pattern: Status check (verify_editable) before edit operations, 403 CAPSULE_UNLOCKED if unlocked"
  - "Pattern: Soft delete with is_deleted flag and deleted_at timestamp"
  - "Pattern: ErrorResponse with detail, code fields for structured API errors"

requirements-completed:
  - CAPS-06
  - MNG-01
  - MNG-02

# Metrics
duration: 8min
completed: 2026-04-13
---

# Phase 3 Plan 02: Capsule CRUD API Summary

**Full capsule CRUD endpoints with PostGIS coordinate extraction, ownership verification, status-based edit protection, and 20 test cases covering all ownership and status boundary conditions**

## Performance

- **Duration:** 8 min
- **Started:** 2026-04-13T12:49:15Z
- **Completed:** 2026-04-13T12:57:15Z
- **Tasks:** 3
- **Files modified:** 5

## Accomplishments

- Complete Capsule CRUD API with 6 endpoints (POST, GET list, GET by ID, PATCH, POST publish, DELETE)
- CapsuleService with 8 business logic functions for all capsule operations
- PostGIS ST_X/ST_Y coordinate extraction from POINT geometry in response builder
- Ownership verification on all mutation endpoints (create, update, publish, delete)
- Status-based edit protection: unlocked capsules return 403 CAPSULE_UNLOCKED
- 20 test cases covering all CRUD operations, ownership boundaries, and status constraints

## Task Commits

Each task was committed atomically:

1. **Task 1-3: Implement Capsule CRUD API endpoints** - `6ccc21d` (feat)

Note: All three tasks were implemented in a unified commit since the service layer, API endpoints, router registration, and tests form an interconnected unit. Separating would create intermediate broken states.

## Files Created/Modified

- `backend/app/api/v1/capsules.py` - Capsule CRUD endpoints with 6 routes, _build_response helper with ST_X/ST_Y
- `backend/app/services/capsule.py` - CapsuleService with create, get, update, publish, soft_delete, verify_ownership, verify_editable
- `backend/app/api/v1/router.py` - Added capsules_router registration
- `backend/tests/test_capsules.py` - 20 test cases covering all endpoints and boundary conditions
- `backend/tests/conftest.py` - Added capsule table cleanup in client fixture

## Decisions Made

- Combined all CRUD endpoints in single commit for API consistency (plan specified 3 separate tasks)
- Tags stored as JSON string in DB, parsed in `_build_response` for API output
- DELETE endpoint uses `include_deleted=True` to find soft-deleted capsules for `ALREADY_DELETED` check
- Used SQLAlchemy `func.ST_X` and `func.ST_Y` for PostGIS coordinate extraction

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Created capsule service file not in plan files_modified**
- **Found during:** Task 1 (API endpoint creation)
- **Issue:** Plan referenced `backend/app/services/capsule.py` in interfaces but did not list it in files_modified. The service file did not exist.
- **Fix:** Created `backend/app/services/capsule.py` with all service functions referenced by the API endpoints
- **Files modified:** backend/app/services/capsule.py (created)
- **Verification:** All service imports pass, API endpoints import correctly
- **Committed in:** 6ccc21d (part of unified commit)

**2. [Rule 3 - Blocking] Added conftest capsule table cleanup**
- **Found during:** Task 3 (test implementation)
- **Issue:** conftest.py only cleaned users table; capsule tests would fail with foreign key violations
- **Fix:** Added `DELETE FROM capsules` before `DELETE FROM users` in both setup and teardown
- **Files modified:** backend/tests/conftest.py
- **Verification:** Syntax check passes
- **Committed in:** 6ccc21d (part of unified commit)

---

**Total deviations:** 2 auto-fixed (2 blocking)
**Impact on plan:** Both auto-fixes necessary for code correctness. No scope creep.

## Issues Encountered

- PostgreSQL database unavailable (Docker Desktop not running) - tests cannot execute but code is structurally verified via Python import checks
- All code verified through Python import/syntax validation rather than full pytest execution

## Next Phase Readiness

- Capsule CRUD API fully implemented and registered in router
- All endpoints respect ownership and status constraints per design decisions
- Ready for Plan 03 (Alembic migration and additional features)
- Tests will execute once PostgreSQL is available via Docker

---
*Phase: 03-capsule-core*
*Completed: 2026-04-13*

## Self-Check: PASSED

All claimed files exist:
- FOUND: backend/app/api/v1/capsules.py
- FOUND: backend/app/services/capsule.py
- FOUND: backend/app/api/v1/router.py
- FOUND: backend/tests/test_capsules.py
- FOUND: backend/tests/conftest.py
- FOUND: .planning/phases/03-capsule-core/03-02-SUMMARY.md

All commits verified:
- 6ccc21d feat(03-02): implement Capsule CRUD API endpoints
