---
phase: 05-unlock-push
plan: 05
subsystem: backend-api
tags: [bookmarks, collection, api, rest]
dependency_graph:
  requires:
    - 05-01: Bookmark model and schema
    - 05-03: Push notification infrastructure
    - 05-04: PushService implementation
  provides:
    - Bookmark API endpoints
    - Bookmark collection feature
  affects:
    - backend/app/api/v1/router.py
    - backend/app/api/v1/capsules.py
tech-stack:
  added:
    - FastAPI APIRouter for bookmark endpoints
  patterns:
    - JWT authentication dependency
    - SQLAlchemy async queries
    - Paginated list responses
    - HTTP status codes (201, 404, 409)
key-files:
  created:
    - backend/app/api/v1/bookmarks.py
    - backend/tests/test_bookmarks.py
  modified:
    - backend/app/api/v1/router.py
    - backend/tests/test_capsules.py
decisions:
  - Bookmark only published/unlocked capsules (draft returns 404)
  - UniqueConstraint handles duplicate bookmarks at DB level
  - Full content visible for public capsules (no filtering needed)
metrics:
  duration: 5 minutes
  tasks_completed: 2
  files_created: 2
  files_modified: 2
  tests_added: 18
---

# Phase 5 Plan 5: Bookmark API Endpoints Summary

## One-Liner

Implemented bookmark collection API (D-14, D-15) with POST/DELETE/GET endpoints and verified UNLK-03 public capsule content visibility.

## What Was Built

### Task 1: Bookmark API Endpoints

Created `backend/app/api/v1/bookmarks.py` with four endpoints:

1. **POST /bookmarks** - Create bookmark
   - Validates capsule exists and is published/unlocked
   - Returns 409 Conflict for duplicate bookmarks
   - Returns 404 for non-existent or draft capsules

2. **DELETE /bookmarks/{capsule_id}** - Remove bookmark
   - Returns 404 if bookmark not found
   - Returns 200 with success message on deletion

3. **GET /bookmarks** - List user's bookmarks
   - Paginated response with page/page_size parameters
   - Ordered by created_at descending

4. **GET /bookmarks/check/{capsule_id}** - Check bookmark status
   - Returns `{"bookmarked": true/false}`

Registered bookmarks_router in `backend/app/api/v1/router.py`.

### Task 2: UNLK-03 Verification

Verified that `CapsuleResponse` includes content field and `_build_response()` returns full content for public capsules. No code changes needed - existing implementation already satisfies UNLK-03.

Added test `test_public_capsule_non_owner_sees_full_content` to verify the behavior.

## Deviations from Plan

None - plan executed exactly as written.

## Threat Model Compliance

| Threat ID | Mitigation | Status |
|-----------|------------|--------|
| T-05-10 | user_id from JWT, cannot be forged | Implemented |
| T-05-11 | UniqueConstraint prevents duplicates | Implemented |
| T-05-12 | Full content for unlocked public capsules | Verified |

## Tests Added

### test_bookmarks.py (16 tests)
- test_create_bookmark
- test_create_bookmark_requires_auth
- test_create_bookmark_already_bookmarked_returns_409
- test_create_bookmark_capsule_not_found_returns_404
- test_create_bookmark_draft_capsule_returns_404
- test_delete_bookmark
- test_delete_bookmark_requires_auth
- test_delete_bookmark_not_found_returns_404
- test_list_bookmarks
- test_list_bookmarks_requires_auth
- test_list_bookmarks_pagination
- test_check_bookmark_true
- test_check_bookmark_false
- test_check_bookmark_requires_auth
- test_unlocked_public_capsule_non_owner_sees_content (UNLK-03)

### test_capsules.py (1 test added)
- test_public_capsule_non_owner_sees_full_content

## Commits

| Hash | Message |
|------|---------|
| 45aa871 | feat(05-05): implement bookmark API endpoints for capsule collection |
| 7838269 | test(05-05): add UNLK-03 test for public capsule content visibility |

## Self-Check: PASSED

- [x] bookmarks.py created with all endpoints
- [x] router.py updated with bookmarks_router
- [x] test_bookmarks.py created
- [x] test_capsules.py updated with UNLK-03 test
- [x] Commits exist in git history
