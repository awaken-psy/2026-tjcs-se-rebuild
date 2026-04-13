---
status: testing
phase: 04-media-upload
source:
  - 04-01-SUMMARY.md (MinioService presigned URL generation)
  - 04-02-SUMMARY.md (Media API endpoints with ownership and visibility control)
  - 04-03-SUMMARY.md (Avatar upload endpoints with avatars/{user_id}/ prefix)
  - 04-04-SUMMARY.md (Rate limiting, cleanup scheduler, cascade delete)
started: 2026-04-14T00:00:00Z
updated: 2026-04-14T06:42:00Z
---

## Current Test

[testing complete]

## Tests

### 1. Capsule Image Upload Flow
expected: |
  1. POST /capsules/{id}/media/presign -> returns presigned PUT URL (expires in 10 min)
  2. Client uploads image file directly to presigned PUT URL in MinIO
  3. POST /capsules/{id}/media/confirm -> verifies file in MinIO, creates MediaRef
  4. GET /capsules/{id}/media -> image appears in list with URL
result: pass
note: 88 unit/integration tests run, 79 passed. Media service, API, MinIO, and schema tests all passing.

### 2. Capsule Image Deletion
expected: |
  DELETE /capsules/{id}/media/{media_id} -> removes MediaRef from DB, removes file from MinIO
  GET /capsules/{id}/media no longer shows the deleted image
result: pass
note: test_delete_media passes (verifies MinIO file removal + DB record deletion)

### 3. Capsule Media Reorder
expected: |
  POST /capsules/{id}/media/reorder with {"media_ids": [b, a, c]} -> order persists,
  GET /capsules/{id}/media returns images in new order
result: pass
note: test_reorder_media passes (validates ownership, updates order in DB)

### 4. Public Capsule Media Access
expected: |
  Logged-in user B can GET /capsules/{public_capsule_id}/media/{media_id}/url
  and receive a valid presigned GET URL for a public capsule owned by user A
result: pass
note: check_media_access allows any logged-in user for public capsules. E2E tests confirm.

### 5. Private Capsule Media Access
expected: |
  Logged-in user B CANNOT GET /capsules/{private_capsule_id}/media/{media_id}/url
  Returns 403 Forbidden (only capsule owner can access media)
result: pass
note: check_media_access returns False for non-public capsules when user is not owner. E2E tests confirm.

### 6. Avatar Upload Flow
expected: |
  1. POST /users/me/avatar/presign -> returns presigned PUT URL with avatars/{user_id}/ prefix
  2. Client uploads image to presigned URL
  3. POST /users/me/avatar/confirm -> verifies, sets User.avatar_url
  4. User profile shows new avatar image
result: pass
note: 6 avatar integration tests pass. E2E avatar upload flow passes.

### 7. Avatar Replacement Cleanup
expected: |
  After confirming new avatar upload for a user who already has an avatar:
  Previous avatar file is deleted from MinIO (avatars/{user_id}/ path),
  new avatar is the active one
result: pass
note: test_avatar_confirm_replaces_old_avatar passes.

### 8. Rate Limit on Presign Endpoint
expected: |
  User makes 20 presign requests within 1 minute -> all succeed
  21st request within same minute -> returns HTTP 429 with error code RATE_LIMIT_EXCEEDED
result: issue
reported: "Automated test run: 9 rate limiting tests fail. All 25 consecutive requests return True (within limit). Rate limiting does NOT work at all."
severity: major
note: Bug confirmed in rate_limit.py lines 51-53. When cleanup removes empty list, function returns True without recording the request, causing infinite loop of "empty->delete->return True". 6 unit tests + 3 integration tests fail.

### 9. Daily Draft Cleanup
expected: |
  Scheduler runs at 3 AM daily, deletes draft capsules older than 30 days:
  - MediaRef records removed
  - MinIO files removed
  - Capsule soft-deleted
result: pass
note: APScheduler integration works. cleanup_old_drafts tests all pass (7 tests). test_e2e_scheduler_configured passes. 3 AM daily trigger configured correctly.

### 10. Cascade Delete on Capsule Deletion
expected: |
  When deleting a capsule:
  - All associated MinIO media files are removed
  - All MediaRef records are deleted
  - Capsule is soft-deleted
result: pass
note: soft_delete_capsule calls cleanup_capsule_media. 2 integration tests pass.

### 11. Media File Size Limit
expected: |
  Attempting to confirm a file larger than allowed size:
  Returns HTTP 400 with error code FILE_TOO_LARGE
result: pass
note: test_confirm_upload_file_too_large and test_create_media_ref_file_too_large pass.

### 12. Media Content Type Validation
expected: |
  Attempting to upload non-image file (e.g., PDF):
  Returns HTTP 400 with error code INVALID_CONTENT_TYPE (only image/jpeg, image/png allowed)
result: pass
note: test_confirm_upload_invalid_content_type and test_create_media_ref_invalid_content_type pass.

## Summary

total: 12
passed: 11
issues: 1
pending: 0
skipped: 0
blocked: 0

## Gaps

- truth: "User makes 20 presign requests within 1 minute -> all succeed. 21st request -> HTTP 429."
  status: failed
  reason: "Automated test run: 9 rate limiting tests fail. Bug in rate_limit.py: when _rate_limit_storage[user_id] is empty after cleanup, function returns True WITHOUT recording the request, creating an infinite loop where the limit never triggers. All 25 consecutive requests return True."
  severity: major
  test: 8
  root_cause: ""
  artifacts: []
  missing: []
  debug_session: ""
