---
phase: 04-media-upload
plan: 03
subsystem: api
tags: [avatar, presigned-url, minio, user-profile, image-upload]

# Dependency graph
requires:
  - phase: 04-media-upload plan 01 (MinioService, media schemas)
  - phase: 04-media-upload plan 02 (capsule media API pattern)
provides:
  - Avatar presign and confirm API endpoints
  - Avatar service helpers in media.py
affects: [04-04]

# Tech tracking
tech-stack:
  added: []
  patterns: [avatar path prefix avatars/{user_id}/, old avatar cleanup on replacement]

key-files:
  created:
    - backend/app/api/v1/avatars.py
  modified:
    - backend/app/services/media.py
    - backend/app/api/v1/router.py
    - backend/tests/test_media.py

key-decisions:
  - "Avatar reuses same presigned URL flow as capsule images (per D-13)"
  - "Avatar path prefix avatars/{user_id}/ distinct from capsules/ (per D-14)"
  - "Old avatar deleted from MinIO when new one confirmed"
  - "Avatar confirm passes minio_service from API layer, service does not call get_minio_service internally"

patterns-established:
  - "Avatar helpers in media service accept MinioService as parameter for testability"
  - "AVATAR_VALIDATION_FAILED error code for all avatar validation errors"

requirements-completed: [PROF-01]

# Metrics
duration: 10min
completed: 2026-04-14
---

# Phase 4 Plan 3: Avatar Upload Endpoints Summary

**Avatar presign/confirm API endpoints reusing capsule image presigned URL flow with avatars/{user_id}/ path prefix**

## Performance

- **Duration:** 10 min
- **Started:** 2026-04-13T21:18:32Z
- **Completed:** 2026-04-13T21:28:05Z
- **Tasks:** 3
- **Files modified:** 4 (1 created, 3 modified)

## Accomplishments
- Avatar presign endpoint: POST /users/me/avatar/presign
- Avatar confirm endpoint: POST /users/me/avatar/confirm
- Avatar service helpers: generate_avatar_object_key, get_avatar_presign_url, confirm_avatar_upload
- Old avatar cleanup on replacement (deletes previous avatar from MinIO)
- 6 new integration tests (20 total in test_media.py, all passing)
- Router registered in API

## Task Commits

Each task was committed atomically:

1. **RED phase: Failing tests for avatar upload** - `0ae805f` (test)
2. **GREEN phase: Avatar service helpers + API endpoints + router registration** - `80935e5` (feat)
3. **Fix: Correct mock paths in avatar confirm tests** - `d82bfde` (fix)

## Files Created/Modified
- `backend/app/api/v1/avatars.py` - Avatar presign and confirm API endpoints (NEW)
- `backend/app/services/media.py` - Added generate_avatar_object_key, get_avatar_presign_url, confirm_avatar_upload
- `backend/app/api/v1/router.py` - Registered avatars_router
- `backend/tests/test_media.py` - Added 6 avatar tests, fixed mock paths for existing tests

## Decisions Made
- Avatar helpers accept MinioService as parameter instead of calling get_minio_service() internally, matching the capsule media service pattern and enabling proper mocking at the API layer
- AVATAR_VALIDATION_FAILED error code used for all validation failures (file not found, too large, wrong type)
- Old avatar deletion uses try/except to silently ignore errors (non-critical cleanup)

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Mock paths incorrectly replaced for capsule media tests**
- **Found during:** GREEN phase test run
- **Issue:** Used replace_all to change mock paths, accidentally changed capsule media confirm test paths from `app.services.media.get_minio_service` to `app.api.v1.avatars.get_minio_service`
- **Fix:** Restored original mock paths for capsule media tests while keeping correct `app.api.v1.avatars.get_minio_service` for avatar tests
- **Files modified:** backend/tests/test_media.py
- **Commit:** d82bfde

---

**Total deviations:** 1 auto-fixed (mock path bug)
**Impact on plan:** No scope creep. Fix was test-only, no production code affected.

## Test Results
- 20 tests passing in test_media.py
- 13 capsule media tests (unchanged)
- 6 avatar upload tests (new)
- 1 rate limit placeholder

## Self-Check: PASSED

All 3 created/modified source files exist. All 3 commits (0ae805f, 80935e5, d82bfde) found in git log.

---
*Phase: 04-media-upload*
*Plan: 03*
*Completed: 2026-04-14*
