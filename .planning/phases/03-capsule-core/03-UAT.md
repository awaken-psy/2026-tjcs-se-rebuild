---
status: complete
phase: 03-capsule-core
source: 03-01-SUMMARY.md, 03-02-SUMMARY.md, 03-03-SUMMARY.md, 03-04-SUMMARY.md, 03-05-SUMMARY.md, 03-06-SUMMARY.md
started: 2026-04-14T00:00:00Z
updated: 2026-04-14T01:00:00Z
---

## Current Test

[testing complete]

## Tests

### 1. Cold Start Smoke Test
expected: Start the backend application from scratch. Server boots without errors, any seed/migration completes, and the health check or basic API query returns live data.
result: pass

### 2. Create Capsule (Draft)
expected: POST /capsules with owner JWT, title, text, location (lat, lng), and unlock_type='none'. Returns 201 with capsule object including id, status='draft', PostGIS coordinates in response.
result: pass

### 3. List User's Capsules
expected: GET /capsules returns only the authenticated user's capsules. Supports status filter (?status=draft) and pagination (?page=1&page_size=10).
result: pass

### 4. Get Single Capsule with Coordinates
expected: GET /capsules/{id} returns capsule with latitude and longitude extracted from PostGIS POINT geometry (not raw WKB), plus views_count field.
result: pass

### 5. Update Capsule Before Unlock
expected: PATCH /capsules/{id} as owner on draft capsule updates fields and returns 200. Attempting to update a published/unlocked capsule returns 403 CAPSULE_UNLOCKED. Non-owner returns 403.
result: issue
reported: "Updating published capsule returns 200 (should return 403). Non-owner update also returns 200 instead of 403."
severity: major

### 6. Publish Capsule
expected: POST /capsules/{id}/publish as owner on draft capsule changes status to 'published' and returns updated capsule. Non-owner returns 403.
result: issue
reported: "Non-owner can publish capsules (returns 200 instead of 403)."
severity: major

### 7. Soft Delete Capsule
expected: DELETE /capsules/{id} as owner sets is_deleted=true and deleted_at timestamp. Capsule no longer appears in GET /capsules list. Deleting already-deleted capsule returns 409 ALREADY_DELETED.
result: issue
reported: "Delete returns 200 (not 409) for already-deleted capsule, though it returns correct error message. Non-owner can also delete (returns 200)."
severity: major

### 8. View Tracking on Public Capsule
expected: GET /capsules/{id} as non-owner on a published capsule increments views_count. Repeated views within 1 minute are debounced (count does not increase).
result: pass

### 9. Get Capsule Statistics
expected: GET /capsules/{id}/stats as capsule owner returns views_count, likes_count, unlocks_count. Non-owner returns 403.
result: issue
reported: "Non-owner can access stats (returns 200 instead of 403)."
severity: major

### 10. Like Capsule
expected: POST /capsules/{id}/like increments likes_count and returns updated stats. Like dedup deferred to Phase 7.
result: pass

### 11. Pagination Validation
expected: GET /capsules?page=0 or ?page_size=0 or ?page_size=101 returns 422 validation error. Valid values (1-100) return 200.
result: pass

### 12. Test Suite Passes
expected: Run pytest tests/test_capsules.py - tests pass. Run pytest tests/test_stats.py - tests pass.
result: issue
reported: "11 failed, 29 passed, 1 error. Failures are ownership/permission tests and error response format mismatches."
severity: major

## Summary

total: 12
passed: 7
issues: 5
pending: 0
skipped: 0
blocked: 0

## Gaps

- truth: "Published capsules should be immutable (return 403 CAPSULE_UNLOCKED on update)"
  status: failed
  reason: "User reported: updating published capsule returns 200 instead of 403"
  severity: major
  test: 5
  root_cause: ""
  artifacts: []
  missing: []

- truth: "Non-owner should not be able to update capsules (return 403)"
  status: failed
  reason: "User reported: non-owner can update capsule, returns 200"
  severity: major
  test: 5
  root_cause: ""
  artifacts: []
  missing: []

- truth: "Non-owner should not be able to publish capsules (return 403)"
  status: failed
  reason: "User reported: non-owner can publish, returns 200"
  severity: major
  test: 6
  root_cause: ""
  artifacts: []
  missing: []

- truth: "Non-owner should not be able to delete capsules (return 403)"
  status: failed
  reason: "User reported: non-owner can delete, returns 200"
  severity: major
  test: 7
  root_cause: ""
  artifacts: []
  missing: []

- truth: "Non-owner should not be able to access stats (return 403)"
  status: failed
  reason: "User reported: non-owner can access stats, returns 200"
  severity: major
  test: 9
  root_cause: ""
  artifacts: []
  missing: []
