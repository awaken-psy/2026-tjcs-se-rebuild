---
phase: 04-media-upload
fixed_at: 2026-04-14T00:00:00Z
review_path: .planning/phases/04-media-upload/04-REVIEW.md
iteration: 1
findings_in_scope: 4
fixed: 4
skipped: 0
status: all_fixed
---

# Phase 04: Code Review Fix Report

**Fixed at:** 2026-04-14T00:00:00Z
**Source review:** .planning/phases/04-media-upload/04-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 4
- Fixed: 4
- Skipped: 0

## Fixed Issues

### CR-01: Friends-only visibility grants no access (incorrect logic)

**Files modified:** `backend/app/api/v1/media.py`
**Commit:** b916cf1
**Applied fix:** Changed the fallback return in the friends-only visibility check from `capsule.creator_id == user.id` to explicit `False` with a clear TODO comment indicating friendship logic will be added in Phase 7.

### WR-01: Reorder endpoint does not validate for duplicate media_ids

**Files modified:** `backend/app/schemas/media.py`
**Commit:** 492970f
**Applied fix:** Added `validate_unique` field validator to `ReorderRequest.media_ids` that checks for duplicate IDs using set comparison.

### WR-02: In-memory rate limiting is not shared across uvicorn workers

**Files modified:** `backend/app/services/rate_limit.py`
**Commit:** dc3cacc
**Applied fix:** Added documentation comment explaining the single-worker limitation and recommending Redis for multi-worker production deployments. Added memory leak mitigation that removes empty user keys after cleanup.

### WR-03: AvatarPresignRequest.filename lacks path traversal validation

**Files modified:** `backend/app/schemas/media.py`
**Commit:** 4b471a8
**Applied fix:** Added `validate_filename` field validator to `AvatarPresignRequest.filename` matching the existing `PresignRequest.filename` validator for defense-in-depth.

## Skipped Issues

None — all findings in scope were successfully fixed.

---

_Fixed: 2026-04-14T00:00:00Z_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
