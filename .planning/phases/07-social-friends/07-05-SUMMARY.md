---
phase: 07
plan: 05
subsystem: social-friends
tags:
  - visibility
  - friends
  - access-control
  - map
  - capsules
requires:
  - 07-04 (Friendship model)
provides:
  - Friends-only visibility filtering on map
  - Friends visibility in capsule detail endpoint
  - Bookmarked user access to private capsules
affects:
  - map discovery
  - capsule detail view
tech-stack:
  added:
    - SQLAlchemy subquery for friend IDs
    - Visibility filtering in bbox queries
  patterns:
    - Friend ID subquery (bidirectional)
    - Visibility access matrix
key-files:
  created: []
  modified:
    - backend/app/services/map.py
    - backend/app/schemas/map.py
    - backend/app/api/v1/capsules.py
    - backend/tests/test_map.py
    - backend/tests/test_capsules.py
decisions:
  - Friend visibility uses subquery for accepted friendships (both directions)
  - Owner always sees own capsules regardless of visibility
  - Bookmarked users can access private capsules per D-24
metrics:
  duration: 25 minutes
  tasks_completed: 3
  tests_added: 16
---

# Phase 7 Plan 5: Friends-Only Visibility Filtering Summary

Implemented friends-only visibility filtering for capsules across map and detail views, enabling friends to discover and access friends-only capsules while keeping them private from others.

## What Was Built

### Task 1: Map Service Friends Visibility

Extended `get_capsules_in_bbox()` in `backend/app/services/map.py` to support friends-only visibility:

- Public capsules visible to everyone
- Friends capsules visible to creator and their accepted friends
- Owner can always see their own capsules
- Added visibility field to `MapCapsuleItem` schema for frontend rendering

**Friend ID subquery pattern:**
```python
friend_ids_subquery = (
    select(Friendship.accepter_id).where(
        Friendship.requester_id == user_id,
        Friendship.status == FriendshipStatus.accepted
    ).union(
        select(Friendship.requester_id).where(
            Friendship.accepter_id == user_id,
            Friendship.status == FriendshipStatus.accepted
        )
    )
)
```

### Task 2: Capsule Detail Visibility

Updated `GET /capsules/{id}` endpoint to handle friends visibility:

- Owner can always access
- Public capsules: accessible to everyone with view tracking
- Friends capsules: accessible to creator's accepted friends
- Private capsules: accessible to bookmarked users (D-24)

Added helper functions:
- `_is_friend_of()`: Check accepted friendship between users
- `_has_bookmarked()`: Check if user has bookmarked capsule

### Task 3: Visibility Update Verification

Verified that `PATCH /capsules/{id}` correctly handles visibility changes:
- Owner can change visibility between public/friends/private
- Visibility change blocked after capsule is unlocked
- Non-owner cannot update visibility

## Tests Added

### Map Tests (6 tests in `TestFriendsVisibility`)
- `test_friends_visibility_public_only_for_non_friend`: Non-friend cannot see friends capsules
- `test_friends_visibility_shows_friends_capsule`: Friend can see friends capsules
- `test_friends_capsule_excluded_after_friendship_ends`: Rejected friendship blocks access
- `test_friends_capsule_requires_unlock_status`: Draft capsules hidden regardless of visibility
- `test_map_capsule_item_includes_visibility_field`: Response includes visibility field
- `test_owner_can_see_own_friends_capsule`: Owner sees own capsules

### Capsule Tests (10 tests)
- `TestFriendsVisibilityCapsules`: 5 tests for detail endpoint visibility
- `TestVisibilityUpdate`: 4 tests for visibility update endpoint

## Deviations from Plan

None - plan executed exactly as written.

## Deferred Issues

Pre-existing test failures in unrelated tests:
- `tests/test_bookmarks.py::test_create_bookmark_requires_auth`: Fixture issue (client/auth_client same object)
- `tests/test_stats.py::test_stats_not_owner_returns_403`: Same fixture issue

These are out of scope for this plan and existed before these changes.

## Commits

1. `6a605cd`: feat(07-05): implement friends visibility filtering on map
2. `dac708b`: feat(07-05): implement friends visibility for capsule detail endpoint

## Requirements Satisfied

- **FRND-01**: Friends-only capsules visible only to creator's confirmed friends
- **FRND-02**: Friends can see friends-only capsules on map
- **FRND-03**: Creator can change capsule visibility after creation
- **D-22**: Friends-only capsules shown as semi-transparent pins (visibility field added)
- **D-24**: Private capsules accessible to bookmarked users
- **D-25**: Friends capsules need unlock conditions (status check)
- **D-26**: Visibility control applies to all scenarios
