---
phase: 04-media-upload
plan: 02
subsystem: api
tags: [media, presigned-url, minio, fastapi, crud, image-upload, ownership]

# Dependency graph
requires:
  - phase: 04-media-upload/01
    provides: MinioService, media Pydantic schemas, test scaffolds
provides:
  - Media API router with presign/confirm/list/delete/get-url/reorder endpoints
  - Media service layer with CRUD operations and MinIO verification
  - 28 passing tests (15 service unit + 13 API integration)
affects: [04-03, 04-04, 05-unlock-push, 07-social-friends]

# Tech tracking
tech-stack:
  added: []
  patterns: [visibility-based access control, ownership verification, presigned URL flow, batch reorder]

key-files:
  created:
    - backend/app/services/media.py
    - backend/app/api/v1/media.py
    - backend/tests/test_media_service.py
  modified:
    - backend/app/api/v1/router.py
    - backend/tests/test_media.py

key-decisions:
  - "T-04-05 mitigation: ownership verified before presign/confirm/delete operations"
  - "T-04-06 mitigation: reorder validates all media_ids belong to user's capsules"
  - "T-04-07 mitigation: GET URL checks visibility-based access (public/owner/friends)"
  - "Patch minio at service module level for confirm tests, API module level for presign/get-url tests"
  - "Router registered early (Task 2) to unblock integration testing (Rule 3)"

patterns-established:
  - "Visibility-based access control: public capsule = any user, private = owner only, friends = owner (Phase 7 adds friend check)"
  - "Error code mapping: ValueError from service -> HTTPException with ErrorResponse code"
  - "Presigned URL flow: presign (client uploads) -> confirm (server verifies via stat_object) -> create MediaRef"

requirements-completed: [CAPS-02]

# Metrics
duration: 22min
completed: 2026-04-14
---

# Phase 4 Plan 2: Media API Endpoints Summary

**Media CRUD API with presigned URL upload flow, MinIO verification, ownership guards, and visibility-based access control for capsule images**

## Performance

- **Duration:** 22 min
- **Started:** 2026-04-13T20:42:42Z
- **Completed:** 2026-04-14T05:10:00Z
- **Tasks:** 4
- **Files modified:** 5 (3 created, 2 modified)

## Accomplishments
- Media service layer with create/read/delete/reorder operations and MinIO stat verification
- POST presign endpoint generates presigned PUT URL with ownership check
- POST confirm endpoint verifies file in MinIO and creates MediaRef with size/type validation
- GET list, DELETE, GET URL, and POST reorder endpoints with proper access control
- 28 tests passing: 15 service unit tests + 13 API integration tests

## Task Commits

Each task was committed atomically:

1. **Task 1: Media service layer with CRUD and validation** - `8b4ad3d` (feat)
2. **Task 2: Media API endpoints for presign and confirm** - `922e1f3` (feat)
3. **Task 3: List, delete, get-url, and reorder endpoints** - `c9a49ba` (feat)
4. **Task 4: Register media router in API v1 router** - `6d3bcda` (feat)

## Files Created/Modified
- `backend/app/services/media.py` - Media business logic: CRUD, MinIO verification, ownership checks, reorder
- `backend/app/api/v1/media.py` - FastAPI router with 6 endpoints: presign, confirm, list, delete, get-url, reorder
- `backend/tests/test_media_service.py` - 15 unit tests for media service layer
- `backend/tests/test_media.py` - 13 integration tests for media API endpoints (replaced Wave 0 stubs)
- `backend/app/api/v1/router.py` - Added media router registration

## Decisions Made
- Presigned PUT URL: 10-minute expiry for upload, GET URL: 5-minute expiry for access
- Error code mapping: service layer raises ValueError, API layer maps to HTTPException with ErrorResponse codes (FILE_NOT_UPLOADED, FILE_TOO_LARGE, INVALID_CONTENT_TYPE)
- Visibility-based access control: public capsules allow any logged-in user to view media; private/friends restricted to owner (friend check deferred to Phase 7 per D-12)
- Patch location for mocks: confirm tests patch at `app.services.media.get_minio_service` (where create_media_ref calls it); presign/get-url tests patch at `app.api.v1.media.get_minio_service`

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Reorder test mock side_effect returning AsyncMock instead of value**
- **Found during:** Task 1 (test_media_service.py)
- **Issue:** `mock_get_media.side_effect` was set to `[AsyncMock(return_value=media)]` which returned an AsyncMock object instead of the media value, causing capsule_id mismatch
- **Fix:** Changed to `new_callable=AsyncMock` with `side_effect=[media_1, media_2, media_3]` to return values directly
- **Files modified:** backend/tests/test_media_service.py
- **Verification:** All 15 service tests pass
- **Committed in:** 8b4ad3d (Task 1 commit)

**2. [Rule 3 - Blocking] Router registered early to enable integration testing**
- **Found during:** Task 2 (presign/confirm tests)
- **Issue:** Integration tests returned 404 because media router was not registered in api_router yet (Task 4)
- **Fix:** Moved router registration to Task 2 so integration tests could execute
- **Files modified:** backend/app/api/v1/router.py
- **Verification:** All 7 presign/confirm tests pass
- **Committed in:** Task 2 work, formally committed as Task 4 (`6d3bcda`)

**3. [Rule 3 - Blocking] MinIO mock patch location for confirm tests**
- **Found during:** Task 2 (confirm upload tests)
- **Issue:** Tests patched `app.api.v1.media.get_minio_service` but create_media_ref calls `get_minio_service()` imported in `app.services.media`, causing real MinIO connection attempts (S3Error: NoSuchBucket)
- **Fix:** Changed confirm tests to patch at `app.services.media.get_minio_service` where the actual call originates
- **Files modified:** backend/tests/test_media.py
- **Verification:** All 4 confirm tests pass
- **Committed in:** 922e1f3 (Task 2 commit)

**4. [Rule 1 - Bug] Missing MediaRef import in media API module**
- **Found during:** Task 3 (check_media_access type hint)
- **Issue:** `NameError: name 'MediaRef' is not defined` in media.py due to missing import
- **Fix:** Added `from app.models.media_ref import MediaRef` to imports
- **Files modified:** backend/app/api/v1/media.py
- **Verification:** All 30 media tests pass
- **Committed in:** c9a49ba (Task 3 commit)

---

**Total deviations:** 4 auto-fixed (2 bugs, 2 blocking)
**Impact on plan:** All fixes necessary for correct test execution and import resolution. No scope creep.

## Issues Encountered
- Python `python` command on Windows resolved to Windows Store stub (exit code 49) - used `.venv/Scripts/python.exe` instead
- Mock patch location matters: must patch at the module where the function is *used*, not where it is *defined*

## User Setup Required
None - no external service configuration required beyond MinIO (configured in Plan 01).

## Next Phase Readiness
- Media API endpoints ready for Plan 03 (avatar upload) and Plan 04 (rate limiting)
- Friends-only visibility access check TODO in place for Phase 7
- All endpoints enforce ownership verification per threat model T-04-05, T-04-06, T-04-07

---
*Phase: 04-media-upload*
*Plan: 02*
*Completed: 2026-04-14*