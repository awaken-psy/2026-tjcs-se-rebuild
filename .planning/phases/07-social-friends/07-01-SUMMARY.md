---
phase: 07
slug: social-friends
plan: 01
type: execute
status: completed
completed_at: "2026-04-15"
requirements_satisfied:
  - SOCL-01
files_modified:
  - backend/app/schemas/like.py
  - backend/app/api/v1/likes.py
  - backend/app/api/v1/router.py
  - backend/tests/test_likes.py
tests_passed: 10
---

# Summary: 07-01 Like API

## Objective
Implement Like toggle API endpoint for social interaction with capsules.

## Tasks Completed

### Task 1: Create Like schemas and test stubs
- Created `backend/app/schemas/like.py` with `LikeToggleResponse` schema
  - Fields: `liked: bool`, `likes_count: int`
  - Per D-04: Only count returned, no user list
- Created `backend/tests/test_likes.py` with 10 test cases
- All test stubs collected successfully

### Task 2: Implement Like toggle endpoint
- Created `backend/app/api/v1/likes.py` with `POST /likes/{capsule_id}` endpoint
- Toggle behavior:
  - If not liked: create like, increment `likes_count` atomically
  - If already liked: delete like, decrement `likes_count` atomically
- Validation:
  - Capsule must exist and not be deleted
  - Status must be `published` or `unlocked`
  - Private capsules only accessible by owner
- Registered router in `backend/app/api/v1/router.py`
- All 10 tests pass

## Key Decisions

| Decision | Rationale |
|----------|-----------|
| Toggle behavior (single endpoint) | Simpler API design - same endpoint for like/unlike |
| Atomic counter updates | Use SQLAlchemy `update()` statement for race-safety |
| No LikeCreate schema | capsule_id comes from path parameter, not body |

## Tests Verified

| Test | Description | Status |
|------|-------------|--------|
| test_toggle_like_creates_like | Like creates record, count +1 | ✓ |
| test_toggle_unlike_removes_like | Unlike removes record, count -1 | ✓ |
| test_like_nonexistent_capsule_returns_404 | Non-existent capsule returns 404 | ✓ |
| test_like_draft_capsule_returns_404 | Draft capsule returns 404 | ✓ |
| test_like_requires_auth | Unauthenticated request returns 401 | ✓ |
| test_like_published_capsule | Published capsule can be liked | ✓ |
| test_creator_can_like_own_capsule | Per D-11: owner can like | ✓ |
| test_like_private_capsule_by_non_owner_returns_404 | Private capsule access control | ✓ |
| test_likes_count_increments_atomically | Multi-user atomicity | ✓ |
| test_likes_count_decrements_on_unlike | Toggle cycle works | ✓ |

## Requirements Satisfied

- **SOCL-01**: User can like a public unlocked capsule ✓

## Verification

```bash
# Run tests
pytest backend/tests/test_likes.py -v

# Verify router registration
grep -n "likes_router" backend/app/api/v1/router.py
```

## Threat Model Addressed

| Threat | Mitigation |
|--------|------------|
| T-07-01 Tampering | Validate capsule_id, check accessibility |
| T-07-02 Counter tampering | Atomic SQL UPDATE for counter |
| T-07-03 Information disclosure | Only count returned (per D-04) |
