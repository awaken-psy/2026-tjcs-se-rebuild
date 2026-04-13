---
status: diagnosed
phase: 03-capsule-core
source: 03-01-SUMMARY.md, 03-02-SUMMARY.md, 03-03-SUMMARY.md, 03-04-SUMMARY.md, 03-05-SUMMARY.md, 03-06-SUMMARY.md
started: 2026-04-14T00:00:00Z
updated: 2026-04-14T01:30:00Z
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
reported: "Delete returns 403 (not 409) for already-deleted capsule. Non-owner can also delete."
severity: major

### 8. View Tracking on Public Capsule
expected: GET /capsules/{id} as non-owner on a published capsule increments views_count. Repeated views within 1 minute are debounced (count does not increase).
result: pass

### 9. Get Capsule Statistics
expected: GET /capsules/{id}/stats as capsule owner returns views_count, likes_count, unlocks_count. Non-owner returns 403.
result: pass

### 10. Like Capsule
expected: POST /capsules/{id}/like increments likes_count and returns updated stats. Like dedup deferred to Phase 7.
result: pass

### 11. Pagination Validation
expected: GET /capsules?page=0 or ?page_size=0 or ?page_size=101 returns 422 validation error. Valid values (1-100) return 200.
result: pass

### 12. Test Suite Passes
expected: Run pytest tests/test_capsules.py - tests pass. Run pytest tests/test_stats.py - tests pass.
result: issue
reported: "11 failed, 29 passed, 1 error. Failures caused by 3 root causes: fixture cookie sharing, verify_editable logic gap, and error response format nesting."
severity: major

## Summary

total: 12
passed: 8
issues: 4
pending: 0
skipped: 0
blocked: 0

## Gaps

- truth: "Published capsules should be immutable (return 403 on update)"
  status: diagnosed
  reason: "Updating published capsule returns 200 instead of 403"
  severity: major
  test: 5
  root_cause: "verify_editable() in capsule.py:104 only checks status != 'unlocked', but published capsules should also be immutable. Should check status != 'draft' (only drafts are editable)."
  artifacts:
    - path: "backend/app/services/capsule.py"
      issue: "verify_editable only blocks 'unlocked' status, allows 'published'"
  missing:
    - "Change verify_editable to return capsule.status == CapsuleStatus.draft"

- truth: "Non-owner should be blocked from mutation endpoints (403 NOT_OWNER)"
  status: diagnosed
  reason: "pytest test_delete_not_owner_returns_403 returns 200 instead of 403"
  severity: major
  test: 5, 6, 7
  root_cause: "conftest.py auth_client fixture returns same client object. When test registers second user, cookies are overwritten on shared client, so 'second user' request uses first user's auth. API ownership checks are correct — the tests are wrong."
  artifacts:
    - path: "backend/tests/conftest.py"
      issue: "auth_client fixture shares client object; cookie overwrite causes false negatives"
  missing:
    - "Fix non-owner tests to create separate AsyncClient instances for second user"

- truth: "Error response format should be consistent (accessing code field)"
  status: diagnosed
  reason: "test_soft_delete KeyError: 'code' — API returns nested {detail: {detail, code}} but test expects flat {code}"
  severity: minor
  test: 7, 12
  root_cause: "HTTPException(detail=ErrorResponse(...).model_dump()) wraps error inside FastAPI's detail key. Tests expect response.json()['code'] but actual structure is response.json()['detail']['code']. Either flatten API responses or fix tests."
  artifacts:
    - path: "backend/app/api/v1/capsules.py"
      issue: "ErrorResponse.model_dump() nested inside HTTPException detail parameter"
    - path: "backend/tests/test_capsules.py"
      issue: "Tests access response.json()['code'] instead of response.json()['detail']['code']"
  missing:
    - "Standardize error response format across all endpoints"

- truth: "Already-deleted capsule should return 409 not 403"
  status: diagnosed
  reason: "DELETE on already-deleted returns 403 with ALREADY_DELETED code, not 409"
  severity: minor
  test: 7
  root_cause: "delete_capsule_endpoint raises HTTPException(status_code=403) for ALREADY_DELETED. Should be 409 Conflict per REST conventions."
  artifacts:
    - path: "backend/app/api/v1/capsules.py"
      issue: "Line 270: status_code=403 should be status_code=409 for ALREADY_DELETED"
  missing:
    - "Change status code from 403 to 409 for ALREADY_DELETED case"
