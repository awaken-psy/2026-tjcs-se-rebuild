---
phase: 04-media-upload
reviewed: 2026-04-14T00:00:00Z
depth: standard
files_reviewed: 16
files_reviewed_list:
  - backend/app/api/v1/avatars.py
  - backend/app/api/v1/media.py
  - backend/app/api/v1/router.py
  - backend/app/main.py
  - backend/app/schemas/media.py
  - backend/app/services/capsule.py
  - backend/app/services/cleanup.py
  - backend/app/services/media.py
  - backend/app/services/minio.py
  - backend/app/services/rate_limit.py
  - backend/tests/test_cleanup.py
  - backend/tests/test_media.py
  - backend/tests/test_media_e2e.py
  - backend/tests/test_media_schemas.py
  - backend/tests/test_media_service.py
  - backend/tests/test_minio_service.py
  - backend/tests/test_rate_limit.py
findings:
  critical: 1
  warning: 3
  info: 5
  total: 9
status: issues_found
---

# Phase 04: Code Review Report

**Reviewed:** 2026-04-14T00:00:00Z
**Depth:** standard
**Files Reviewed:** 16
**Status:** issues_found

## Summary

The Phase 04 media upload implementation is well-structured with solid presigned-URL flow, proper MinIO integration, and good test coverage across unit, integration, and E2E layers. Security measures (path traversal prevention, content-type validation, size limits) are correctly implemented. However, two issues warrant attention before the UAT checkpoint: a correctness bug in the friends-only visibility access check, and a scalability limitation with the in-memory rate limiter under multi-worker deployment. Three additional code quality issues are also noted.

---

## Critical Issues

### CR-01: Friends-only visibility grants no access (incorrect logic)

**File:** `backend/app/api/v1/media.py:267-269`
**Issue:** When a capsule's visibility is `friends`, the access check returns `capsule.creator_id == user.id` (owner check) instead of granting access to friends. This means friends get exactly the same access as private users -- they are always denied. The TODO comment at line 268 acknowledges the missing friendship check, but the current fallback logic is identical to the private case, providing no value for Phase 4 friends-only capsules.

**Fix:**
```python
# Friends-only: friend check deferred to Phase 7 (D-12)
if capsule.visibility == Visibility.friends:
    # TODO: Check friendship in Phase 7
    return False  # Temporarily deny until Phase 7 friendship logic is added
```

Or, if the intent is to grant friends access (not just owner), the logic must not silently fall through to the same check as private capsules.

---

## Warnings

### WR-01: Reorder endpoint does not validate for duplicate media_ids

**File:** `backend/app/api/v1/media.py:488-521`
**Issue:** The `reorder_media_endpoint` accepts a list of `media_ids` and processes each in order, assigning sequential `order` values. If the list contains duplicate IDs (e.g., `[3, 3, 1]`), `reorder_media_service` will assign two different `order` values to the same media item. The schema validator `ReorderRequest` does not check for uniqueness. Additionally, the service does not deduplicate.

**Fix:** Add a uniqueness validator in the schema:
```python
@field_validator("media_ids")
@classmethod
def validate_unique(cls, v: list[int]) -> list[int]:
    if len(v) != len(set(v)):
        raise ValueError("media_ids must not contain duplicates")
    if len(v) == 0:
        raise ValueError("media_ids cannot be empty")
    return v
```

### WR-02: In-memory rate limiting is not shared across uvicorn workers

**File:** `backend/app/services/rate_limit.py:17-18`
**Issue:** `_rate_limit_storage` is a module-level dict. In a uvicorn deployment with multiple workers (`uvicorn --workers N`), each worker process has its own memory space, so rate limits are enforced per-worker, not globally. A user can make 20 requests per worker, effectively getting `20 * N` requests per minute.

Additionally, user IDs accumulate in `_rate_limit_storage` indefinitely -- the cleanup at line 39-42 removes timestamps from each user's list but never deletes the key when the list becomes empty, causing a slow memory leak for inactive users.

**Fix:** The in-memory implementation should be documented as single-worker only. For multi-worker production deployments, replace with Redis-based rate limiting. As a mitigation for the memory leak, remove user keys with empty lists:
```python
if not _rate_limit_storage[user_id]:
    del _rate_limit_storage[user_id]
    return True
```

### WR-03: AvatarPresignRequest.filename lacks path traversal validation and is never used

**File:** `backend/app/schemas/media.py:73-77` and `backend/app/api/v1/avatars.py:49-53`
**Issue:** Two concerns in one field:
1. `AvatarPresignRequest.filename` lacks the path-traversal validator that `PresignRequest.filename` has (line 15-21). While the filename is not used to construct object keys (keys use UUID), the inconsistent validation is a code quality issue -- a future developer might assume the field is safe.
2. `get_avatar_presign_url` derives the object key from `user_id` and `content_type` only, completely ignoring `filename`. The field is validated (as a string) but never consumed, adding unnecessary API surface.

**Fix:** Either remove `filename` from `AvatarPresignRequest`, or add a matching path-traversal validator for defense-in-depth:
```python
class AvatarPresignRequest(BaseModel):
    filename: str
    content_type: Literal["image/jpeg", "image/png"]

    @field_validator("filename")
    @classmethod
    def validate_filename(cls, v: str) -> str:
        if "/" in v or "\\" in v or ".." in v:
            raise ValueError("Invalid filename")
        return v
```

---

## Info

### IN-01: Unused import alias in media.py

**File:** `backend/app/api/v1/media.py:28-35`
**Issue:** `delete_media` and `reorder_media` are imported from `app.services.media` with aliases:
```python
delete_media as delete_media_service,
reorder_media as reorder_media_service,
```
Both are called directly as `delete_media_service` and `reorder_media_service` in the file. The alias is unnecessary -- the functions can be imported and used by their original names. No functional impact.

### IN-02: Unused db parameter in cleanup_capsule_media

**File:** `backend/app/services/cleanup.py:93`
**Issue:** The `db` parameter is documented as "(unused but kept for API consistency)" but is present in the function signature. This is misleading for callers who pass a db session expecting it to be used.

**Fix:** Either remove the parameter and update callers, or add `del db` to make the unused intent explicit.

### IN-03: Silent error suppression in confirm_avatar_upload

**File:** `backend/app/services/media.py:322-325`
**Issue:** When deleting the old avatar fails, the exception is silently caught with `pass`. This is likely intentional (so a failed old-avatar deletion does not block avatar updates), but it means old avatar files accumulate in MinIO if the delete fails persistently.

**Fix:** Consider logging the failure even if you do not propagate the error:
```python
try:
    await minio_service.remove_object(user.avatar_url)
except Exception as e:
    print(f"Failed to delete old avatar {user.avatar_url}: {e}")
```

### IN-04: Test placeholder for rate_limit_e2e

**File:** `backend/tests/test_media_e2e.py:548-550`
**Issue:** `test_rate_limit` is an empty `pass # TODO: 04-04` placeholder. This is covered by `test_e2e_rate_limit_enforcement` in the same file and `test_presign_capsule_rate_limit_exceeded` in `test_rate_limit.py`, so no functional gap exists. However, the placeholder should be removed or replaced with a comment pointing to the covering tests.

### IN-05: test_reorder_media_updates_order variable naming is confusing

**File:** `backend/tests/test_media_service.py:182-198`
**Issue:** The test `test_reorder_media_updates_order` creates mocks named `media_1`, `media_2`, `media_3` but assigns them IDs 3, 1, 2 respectively. After reordering `[3, 1, 2]`, assertions check `media_1.order == 0`, `media_2.order == 1`, `media_3.order == 2`. This is correct logic but confusing naming -- a reader might expect `media_1.id == 1`.

**Fix:** Rename mocks to match their IDs for clarity:
```python
media_id3 = MagicMock(spec=MediaRef, id=3, capsule_id=1, order=0)
media_id1 = MagicMock(spec=MediaRef, id=1, capsule_id=1, order=1)
media_id2 = MagicMock(spec=MediaRef, id=2, capsule_id=1, order=2)
# Reorder: [3, 1, 2]
assert media_id3.order == 0
assert media_id1.order == 1
assert media_id2.order == 2
```

---

_Reviewed: 2026-04-14T00:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_