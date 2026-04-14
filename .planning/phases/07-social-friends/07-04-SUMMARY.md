---
phase: 07-social-friends
plan: 04
subsystem: api
tags: [friendship, social, relationships, api, sqlalchemy, alembic]

requires:
  - phase: 02-auth-identity
    provides: User model and authentication
provides:
  - Bidirectional friendship model with status tracking
  - Friend request lifecycle (send, accept, reject, remove)
  - 7-day expiration filter for pending requests
  - get_friend_ids helper for visibility filtering
affects:
  - 07-social-friends (friends-only capsule visibility)
  - 07-social-friends (friend list UI)

tech-stack:
  added: []
  patterns:
    - "Bidirectional relationship with foreign_keys parameter"
    - "UniqueConstraint on pair columns for one friendship per user pair"
    - "Expiration filter via datetime comparison in queries"

key-files:
  created:
    - backend/app/models/friendship.py
    - backend/app/schemas/friendship.py
    - backend/app/api/v1/friendships.py
    - backend/tests/test_friendships.py
    - backend/alembic/versions/1a2068370950_add_friendships_table.py
  modified:
    - backend/app/models/user.py
    - backend/app/models/__init__.py
    - backend/app/api/v1/router.py
    - backend/tests/conftest.py

key-decisions:
  - "Used FriendshipStatus enum (pending, accepted, rejected) per D-12"
  - "UniqueConstraint on (requester_id, accepter_id) to prevent duplicate friendships"
  - "7-day expiration checked via datetime comparison in queries, not background task"
  - "Hard delete on friend removal per D-18 (silent deletion)"

patterns-established:
  - "Bidirectional relationship via foreign_keys parameter in relationship()"
  - "Expiration filter via created_at > threshold in SQLAlchemy queries"

requirements-completed: [SOCL-05, SOCL-06, SOCL-07, SOCL-08]

duration: 15min
completed: 2026-04-15
---

# Phase 7 Plan 4: Friendship Model + API Summary

**Bidirectional friendship model with full request lifecycle (send, accept, reject, remove) and 7-day expiration filter for pending requests.**

## Performance

- **Duration:** 15 min
- **Started:** 2026-04-15T06:53:00Z
- **Completed:** 2026-04-15T07:02:00Z
- **Tasks:** 3
- **Files modified:** 9

## Accomplishments
- Friendship model with bidirectional relationships to User
- Alembic migration applied to create friendships table
- Complete friendship API with 6 endpoints
- 18 tests passing covering all requirements

## Task Commits

Each task was committed atomically:

1. **Task 1: Create Friendship model, schemas, and test stubs** - `afa7ec2` (feat)
2. **Task 2: [BLOCKING] Create Alembic migration and push schema** - `f89992f` (chore)
3. **Task 3: Implement Friendship API endpoints** - `51bee4c` (feat)
4. **Test fix: Add friendships cleanup to conftest** - `82ad9bf` (test)

## Files Created/Modified
- `backend/app/models/friendship.py` - Friendship model with FriendshipStatus enum
- `backend/app/schemas/friendship.py` - Request/response schemas with UserInfo
- `backend/app/api/v1/friendships.py` - 6 API endpoints for friend lifecycle
- `backend/tests/test_friendships.py` - 18 tests for SOCL-05~08
- `backend/alembic/versions/1a2068370950_add_friendships_table.py` - Migration
- `backend/app/models/user.py` - Added friendships_requested/received relationships
- `backend/app/models/__init__.py` - Export Friendship and FriendshipStatus
- `backend/app/api/v1/router.py` - Register friendships router
- `backend/tests/conftest.py` - Add friendships cleanup

## Decisions Made
- Used hard delete for friend removal (D-18: silent deletion)
- Expiration checked via query filter, not background task (simpler implementation)
- Both parties can delete an accepted friendship (either can unfriend)

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed test_already_friends undefined variable**
- **Found during:** Task 3 (running tests)
- **Issue:** Test used `second_user_resp` variable that was never defined
- **Fix:** Added line to get second user's ID before the test assertion
- **Files modified:** backend/tests/test_friendships.py
- **Verification:** All 18 tests pass
- **Committed in:** `51bee4c` (Task 3 commit)

**2. [Rule 3 - Blocking] Added friendships cleanup to conftest**
- **Found during:** Task 3 (test isolation)
- **Issue:** friendships table not cleaned between tests due to foreign key constraint
- **Fix:** Added `DELETE FROM friendships` before `DELETE FROM users` in `_clean_db()`
- **Files modified:** backend/tests/conftest.py
- **Verification:** All tests pass with clean database state
- **Committed in:** `82ad9bf`

---

**Total deviations:** 2 auto-fixed (1 bug, 1 blocking)
**Impact on plan:** Both fixes necessary for correctness and test isolation. No scope creep.

## Issues Encountered
- Migration autogenerate included many PostGIS system table drops - cleaned migration to only include friendships table creation

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Friendship model ready for friends-only capsule visibility checks
- get_friend_ids helper available for visibility filtering
- All API endpoints ready for frontend integration

## Self-Check: PASSED
- All 5 key files exist
- All 4 commits verified in git history

---
*Phase: 07-social-friends*
*Completed: 2026-04-15*
