---
phase: 04-media-upload
plan: 01
subsystem: api
tags: [minio, presigned-url, pydantic, async, media, image-upload]

# Dependency graph
requires:
  - phase: 01-foundation
    provides: MinIO config in settings, docker-compose MinIO service
provides:
  - MinioService with async presigned URL generation
  - Media Pydantic schemas for API contracts
  - Test scaffolds for Wave 0 validation
affects: [04-02, 04-03, 04-04]

# Tech tracking
tech-stack:
  added: [minio>=7.2.0 (already in pyproject.toml)]
  patterns: [run_in_threadpool for async SDK, singleton service, UUID object keys]

key-files:
  created:
    - backend/app/services/minio.py
    - backend/app/schemas/media.py
    - backend/tests/test_minio_service.py
    - backend/tests/test_media_schemas.py
    - backend/tests/test_media.py
  modified: []

key-decisions:
  - "T-04-01 mitigation: generate_object_key sanitizes prefix to prevent path traversal"
  - "All MinIO SDK calls wrapped in run_in_threadpool for async compatibility"
  - "Presigned PUT URL 10-min expiry, GET URL 5-min expiry per CONTEXT.md"

patterns-established:
  - "Async SDK wrapper: run_in_threadpool(client.method, args)"
  - "Singleton service: _instance global + get_service() getter"
  - "Path traversal prevention: strip .., /, \\ from user-supplied paths"

requirements-completed: [CAPS-02, PROF-01]

# Metrics
duration: 9min
completed: 2026-04-14
---

# Phase 4 Plan 1: MinIO Service Layer Summary

**MinIO service with async presigned URL generation and Pydantic media schemas for client-side image upload flow**

## Performance

- **Duration:** 9 min
- **Started:** 2026-04-13T20:29:23Z
- **Completed:** 2026-04-13T20:38:11Z
- **Tasks:** 3
- **Files modified:** 5 (created)

## Accomplishments
- MinioService class with async presigned PUT/GET URL generation
- All MinIO SDK calls wrapped in run_in_threadpool for FastAPI async compatibility
- Media Pydantic schemas with path traversal prevention and content-type validation
- 26 unit tests passing (12 MinIO service + 14 schema tests)

## Task Commits

Each task was committed atomically:

1. **Task 1: MinIO service with async presigned URL methods** - `1ea99e4` (feat)
2. **Task 2: Media Pydantic schemas** - `41179e8` (feat)
3. **Task 3: Wave 0 test scaffolds** - `036201d` (test)

## Files Created/Modified
- `backend/app/services/minio.py` - MinIO service with async wrappers, singleton pattern
- `backend/app/schemas/media.py` - PresignRequest, PresignResponse, MediaResponse, etc.
- `backend/tests/test_minio_service.py` - 12 unit tests for MinioService
- `backend/tests/test_media_schemas.py` - 14 unit tests for schemas
- `backend/tests/test_media.py` - 6 integration test stubs for Wave 0

## Decisions Made
- Presigned PUT URL: 10-minute expiry for upload time buffer
- Presigned GET URL: 5-minute expiry for image access
- Path traversal sanitization added to generate_object_key (T-04-01 mitigation)
- content_type restricted to image/jpeg and image/png only

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Security] Path traversal prevention in generate_object_key**
- **Found during:** Task 1 (test failure)
- **Issue:** generate_object_key("../../../etc/passwd", "jpg") produced key starting with `../../../etc/passwd/`
- **Fix:** Added regex sanitization to strip `..` components and normalize slashes
- **Files modified:** backend/app/services/minio.py
- **Verification:** test_generate_object_key_prevents_path_traversal passes
- **Committed in:** 1ea99e4 (Task 1 commit)

**2. [Rule 3 - Blocking] S3Error constructor signature mismatch**
- **Found during:** Task 1 (test failure)
- **Issue:** Tests used old S3Error constructor with named args, but new minio SDK requires positional args
- **Fix:** Updated test mocks to use correct S3Error(response, code, message, resource, request_id, host_id) signature
- **Files modified:** backend/tests/test_minio_service.py
- **Verification:** All 12 MinIO tests pass
- **Committed in:** 1ea99e4 (Task 1 commit)

---

**Total deviations:** 2 auto-fixed (1 security, 1 blocking)
**Impact on plan:** Both fixes essential for security and test correctness. No scope creep.

## Issues Encountered
- minio SDK S3Error constructor signature changed from named args to positional args - resolved by updating test mocks

## User Setup Required

**MinIO service requires configuration.** Verify:
- MinIO running at `localhost:9000` (API) and `localhost:9001` (console)
- Bucket `timecapsule` exists (created automatically by `ensure_bucket_exists()`)
- Environment variables (defaults in config.py work for dev):
  - `MINIO_ENDPOINT=localhost:9000`
  - `MINIO_ACCESS_KEY=minioadmin`
  - `MINIO_SECRET_KEY=minioadmin`

## Next Phase Readiness
- MinIO service layer ready for Plan 02 (capsule media API endpoints)
- Schemas ready for presign/confirm/list/delete operations
- Test scaffolds in place for integration tests

## Self-Check: PASSED

All 6 created files exist. All 3 commits (1ea99e4, 41179e8, 036201d) found in git log.

---
*Phase: 04-media-upload*
*Plan: 01*
*Completed: 2026-04-14*
