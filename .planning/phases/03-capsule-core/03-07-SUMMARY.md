---
phase: 03-capsule-core
plan: 07
subsystem: testing
tags: [pytest, httpx, async, fixtures, error-responses, rest-conventions]

# Dependency graph
requires:
  - phase: 03-capsule-core
    provides: Capsule CRUD API endpoints and test suite
provides:
  - second_auth_client fixture for isolated multi-user testing
  - Correct 409 Conflict status for ALREADY_DELETED
  - Consistent error response format validation
affects: [phase-03, testing, error-handling]

# Tech tracking
tech-stack:
  added: []
  patterns: [separate-async-client-for-user-isolation, nested-error-detail-format]

key-files:
  created: []
  modified:
    - backend/tests/conftest.py
    - backend/tests/test_capsules.py
    - backend/app/api/v1/capsules.py

key-decisions:
  - "second_auth_client creates a fully independent AsyncClient to avoid cookie collision"
  - "ALREADY_DELETED uses 409 Conflict per REST conventions for resource state conflicts"
  - "Error responses from HTTPException use nested detail format: response.json()['detail']['code']"

patterns-established:
  - "Separate AsyncClient per user: non-owner tests require isolated cookie jars"
  - "409 Conflict for idempotency-rejected operations (already-deleted, already-published)"

requirements-completed: []

# Metrics
duration: 9min
completed: 2026-04-14
---

# Phase 03 Plan 07: Gap Closure Summary

**Fixed 3 UAT gaps: test fixture isolation via second_auth_client, ALREADY_DELETED 409 status, and nested error response format -- all 26 tests passing**

## Performance

- **Duration:** 9 min
- **Started:** 2026-04-13T17:30:53Z
- **Completed:** 2026-04-13T17:39:51Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- Created second_auth_client fixture with independent AsyncClient for proper user isolation
- Fixed ALREADY_DELETED to return 409 Conflict instead of 403 Forbidden
- Standardized all error response assertions to use nested detail format
- All 26 capsule tests now pass with 0 failures and 0 errors

## Task Commits

Each task was committed atomically:

1. **Task 1: Create second_auth_client fixture and fix affected tests** - `aeb487a` (test)
2. **Task 2: Fix error response format and ALREADY_DELETED status code** - `74c1035` (fix)

## Files Created/Modified
- `backend/tests/conftest.py` - Added second_auth_client fixture with separate AsyncClient instance
- `backend/tests/test_capsules.py` - Updated 4 non-owner tests to use second_auth_client; fixed error assertions to nested format; removed unused db fixture param; updated ALREADY_DELETED status expectation
- `backend/app/api/v1/capsules.py` - Changed ALREADY_DELETED status code from 403 to 409

## Decisions Made
- second_auth_client does NOT clean DB itself -- the existing client fixture handles cleanup, avoiding data race between fixtures
- Kept success response assertions (CAPSULE_DELETED) in flat format since endpoint returns `{"detail": ..., "code": ...}` directly, not via HTTPException
- Removed `db: AsyncSession` parameter from test_update_unlocked_capsule_returns_403 since the test uses engine directly and no db fixture exists in conftest

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Removed nonexistent db fixture parameter**
- **Found during:** Task 2 (test execution)
- **Issue:** test_update_unlocked_capsule_returns_403 declared `db: AsyncSession` parameter but no db fixture exists in conftest.py
- **Fix:** Removed unused `db` parameter; test already imports and uses engine directly
- **Files modified:** backend/tests/test_capsules.py
- **Verification:** Test passes after removal
- **Committed in:** 74c1035 (part of Task 2 commit)

**2. [Rule 3 - Blocking] Fixed double-nested error assertions from replace_all**
- **Found during:** Task 2 (code review after bulk replace)
- **Issue:** `replace_all` on `["code"]` -> `["detail"]["code"]` also changed previously fixed `["detail"]["code"]` into `["detail"]["detail"]["code"]`
- **Fix:** Replaced double-nested paths back to single-nested `["detail"]["code"]`
- **Files modified:** backend/tests/test_capsules.py
- **Verification:** All 26 tests pass
- **Committed in:** 74c1035 (part of Task 2 commit)

---

**Total deviations:** 2 auto-fixed (1 bug, 1 blocking)
**Impact on plan:** Both auto-fixes necessary for correctness. No scope creep.

## Issues Encountered
None beyond auto-fixes above.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Phase 03 capsule core is now fully tested and stable with all 26 tests passing
- Error response format is consistent (nested detail for HTTPException errors)
- Ready for Phase 04 (Media Upload) or Phase 05 (Unlock & Push)

## Self-Check: PASSED

- All 3 modified files verified present
- Both task commits verified in git log (aeb487a, 74c1035)
- SUMMARY.md created at expected path

---
*Phase: 03-capsule-core*
*Completed: 2026-04-14*
