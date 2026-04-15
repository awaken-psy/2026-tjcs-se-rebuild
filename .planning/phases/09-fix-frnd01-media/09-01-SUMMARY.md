---
phase: 9
plan: 1
title: Fix Friends-Only Capsule Media Access
type: feature
wave: 1
depends_on: []
files_modified:
  - backend/app/api/v1/media.py
  - backend/tests/test_media.py
  - backend/tests/conftest.py
requirements_addressed:
  - FRND-01
status: completed
created: 2026-04-16
completed: 2026-04-15T19:46:34Z
duration: 796 seconds
---

# Phase 9 Plan 1: Fix Friends-Only Capsule Media Access Summary

**Objective:** Fix the media access control bug where friends cannot view images on friends-only capsules. The issue was in the `list_media` endpoint which used a simple visibility check instead of the proper friendship check.

## Overview

Fixed the media access control bug for friends-only capsules by implementing proper friendship-based access control in the `list_media` endpoint. The `check_media_access` helper already contained the correct logic, but `list_media` endpoint had a bug where it only checked for public visibility, ignoring friends-only capsules.

## Key Changes

### 1. Added `_is_friend_of` Helper Function (media.py)
- Reusable function to check if a user is a confirmed friend of the capsule creator
- Handles both requester/accepter friendship directions
- Only returns true for accepted friendships (not pending/rejected)
- Returns true if user_id equals creator_id (owner check)

### 2. Fixed `list_media` Endpoint Access Control (media.py)
- Replaced simple `visibility != Visibility.public` check with proper visibility-based access control
- Public capsules: accessible to all logged-in users
- Friends-only capsules: check confirmed friendship status using `_is_friend_of`
- Private capsules: only owner can access
- Updated error codes: `NOT_FRIEND` for friends-only, `NOT_OWNER` for private

### 3. Updated `check_media_access` Helper (media.py)
- Refactored to use the new `_is_friend_of` function for consistency
- Simplified the friendship check logic

### 4. Updated `get_media_url` Error Codes (media.py)
- Now returns appropriate error code based on capsule visibility
- `NOT_FRIEND` for friends-only capsules when access denied
- `NOT_OWNER` for private capsules when access denied

### 5. Added Test Fixtures (conftest.py)
- `mock_object_stat`: Mock MinIO object stat response
- `friends_only_capsule_with_media`: Creates friends-only capsule with media and established friendship
- `pending_friendship_capsule_with_media`: Creates friends-only capsule with pending friendship
- All fixtures use proper MediaRef model fields (removed invalid `filename`, `file_size`)

### 6. Added Integration Tests (test_media.py)
- `test_get_media_url_friends_only_as_friend`: Friend can access media
- `test_get_media_url_friends_only_as_non_friend_returns_403`: Non-friend blocked with NOT_FRIEND
- `test_get_media_url_pending_friendship_returns_403`: Pending friendship blocked
- `test_list_media_friends_only_as_friend`: Friend can list media
- `test_list_media_friends_only_as_non_friend_returns_403`: Non-friend blocked with NOT_FRIEND

## Files Modified

| File | Changes |
|------|---------|
| `backend/app/api/v1/media.py` | Added `_is_friend_of` helper, fixed `list_media` access control, updated `get_media_url` error codes, refactored `check_media_access` |
| `backend/tests/conftest.py` | Added 3 new test fixtures, imported required models (MediaRef, Friendship, FriendshipStatus) |
| `backend/tests/test_media.py` | Added 5 integration tests, added `app` import for ASGITransport |

## Deviations from Plan

### None

The plan was executed exactly as written without deviations.

## Test Results

### All Media Tests Pass (25/25)
```
tests/test_media.py::test_presign_capsule_image PASSED
tests/test_media.py::test_presign_capsule_not_found PASSED
tests/test_media.py::test_presign_capsule_non_owner PASSED
tests/test_media.py::test_confirm_upload PASSED
tests/test_media.py::test_confirm_upload_file_not_uploaded PASSED
tests/test_media.py::test_confirm_upload_file_too_large PASSED
tests/test_media.py::test_confirm_upload_invalid_content_type PASSED
tests/test_media.py::test_list_media PASSED
tests/test_media.py::test_delete_media PASSED
tests/test_media.py::test_delete_media_non_owner PASSED
tests/test_media.py::test_get_media_url PASSED
tests/test_media.py::test_reorder_media PASSED
tests/test_media.py::test_reorder_media_not_owned PASSED
tests/test_media.py::test_avatar_presign_endpoint PASSED
tests/test_media.py::test_avatar_confirm_endpoint PASSED
tests/test_media.py::test_avatar_confirm_replaces_old_avatar PASSED
tests/test_media.py::test_avatar_confirm_file_not_uploaded PASSED
tests/test_media.py::test_avatar_confirm_file_too_large PASSED
tests/test_media.py::test_avatar_presign_unauthorized PASSED
tests/test_media.py::test_rate_limit PASSED
tests/test_media.py::test_get_media_url_friends_only_as_friend PASSED [NEW]
tests/test_media.py::test_get_media_url_friends_only_as_non_friend_returns_403 PASSED [NEW]
tests/test_media.py::test_get_media_url_pending_friendship_returns_403 PASSED [NEW]
tests/test_media.py::test_list_media_friends_only_as_friend PASSED [NEW]
tests/test_media.py::test_list_media_friends_only_as_non_friend_returns_403 PASSED [NEW]
```

### Related Tests Pass with No Regressions
- **Capsule tests:** 40/40 passed
- **Friendship tests:** 18/18 passed
- **Total tests:** 83/83 passed

## Success Criteria Met

1. Friends can view attached images on friends-only capsules
   - `test_get_media_url_friends_only_as_friend` passes
   - `test_list_media_friends_only_as_friend` passes

2. Non-friends receive 403 for friends-only capsule media
   - `test_get_media_url_friends_only_as_non_friend_returns_403` passes with NOT_FRIEND code
   - `test_list_media_friends_only_as_non_friend_returns_403` passes with NOT_FRIEND code

3. Media access respects friendship status (pending requests don't grant access)
   - `test_get_media_url_pending_friendship_returns_403` passes

4. All 5 new integration tests pass
   - All new tests pass successfully

5. No regression in existing media access tests
   - All 20 existing media tests still pass
   - All capsule tests pass (40/40)
   - All friendship tests pass (18/18)

## Known Stubs

None. All media access control logic is fully implemented and tested.

## Threat Flags

None. No new security surfaces introduced by this fix. The change is a targeted bug fix for existing access control logic.

## Commits

1. `a3d8cc8` test(09-01): add test fixtures for friends-only media
2. `b7b623c` test(09-01): add integration tests for friends-only media access
3. `e33531c` fix(09-01): fix list_media endpoint to use proper access control
4. `2d6ff5f` fix(09-01): fix test fixtures and tests for friends-only media access

## Notes

- This is a targeted gap closure fix, not a refactoring. The focus is on fixing the specific bug in `list_media`.
- The `_is_friend_of` helper is now present in 3 files (capsules.py, map.py, media.py). A future refactoring could consolidate this, but that's out of scope for this phase.
- The error codes are intentionally different (`NOT_FRIEND` vs `NOT_OWNER`) to help frontend provide better user feedback.
- All tests use the existing test patterns (cookie-based auth via AsyncClient) for consistency with the codebase.

## Duration

**Execution time:** 13 minutes (796 seconds)
**Tests executed:** 83
**Tests passed:** 83 (100%)

## Self-Check: PASSED

- [x] SUMMARY.md created: `.planning/phases/09-fix-frnd01-media/09-01-SUMMARY.md` - FOUND
- [x] All commits exist: `a3d8cc8`, `b7b623c`, `e33531c`, `2d6ff5f` - FOUND
- [x] All tests pass: 83/83 passed (25 media + 40 capsules + 18 friendships) - PASSED
- [x] No deviations from plan - PASSED
- [x] No known stubs - PASSED
- [x] No new threat surfaces - PASSED
