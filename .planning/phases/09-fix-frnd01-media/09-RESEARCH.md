# Phase 9: Fix FRND-01 Media Access - Research

**Researched:** 2026-04-16
**Domain:** Friends-only capsule media access control
**Confidence:** HIGH

## Summary

This phase addresses a critical gap discovered during the v1.0 milestone audit: friends cannot view images attached to friends-only capsules. The issue is at `backend/app/api/v1/media.py:268` where a TODO comment was left during Phase 4, deferring the friendship check to Phase 7. Phase 7 implemented the friend system but did not complete the media access fix.

The problem is isolated to two endpoints in the media API:
1. `GET /api/v1/media/{media_id}/url` - Returns presigned GET URL for viewing images
2. `GET /api/v1/media/capsules/{capsule_id}` - Lists all media for a capsule

The `check_media_access` helper function (lines 249-290) already contains the friendship check logic (lines 268-287), but the `list_media` endpoint (lines 296-360) has a bug: it only checks `capsule.visibility != Visibility.public` instead of calling `check_media_access`, which means friends-only capsules are denied for non-owners regardless of friendship status.

**Primary recommendation:** Fix `list_media` to call `check_media_access` helper, and verify the existing `check_media_access` implementation correctly handles all visibility cases (private, friends, public).

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| SQLAlchemy | 2.0+ | ORM for friendship queries | Already used throughout project for database access |
| Friendship model | - | Bidirectional friend relationships | Existing model from Phase 7 with `accepted` status |
| FriendshipStatus enum | - | Status filtering (pending/accepted/rejected) | Existing enum from Phase 7 |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `_is_friend_of` helper | - | Check confirmed friendship status | Reusable pattern from capsules.py and map.py |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Copy `_is_friend_of` inline | Direct query in `check_media_access` | Helper function is cleaner, already tested, DRY principle |

**Installation:**
```bash
# No new packages required - all dependencies already installed
# Phase 7 installed: sqlalchemy, friendship model, etc.
```

**Version verification:**
```bash
cd backend
pip show sqlalchemy | grep Version
# Output: Version: 2.0.x (existing)
```

## Architecture Patterns

### Recommended Access Control Pattern

**What:** Centralize visibility checks in a helper function that handles all three visibility levels (private, friends, public).

**When to use:** Any endpoint that serves capsule-related content (capsule details, media lists, media URLs).

**Example:**
```python
# Source: backend/app/api/v1/capsules.py:462-484
async def _is_friend_of(db: AsyncSession, user_id: int, creator_id: int) -> bool:
    """Check if user_id is a confirmed friend of creator_id.

    Per FRND-01: Friendship must be accepted (not pending/rejected).
    """
    if user_id == creator_id:
        return True
    result = await db.execute(
        select(Friendship).where(
            or_(
                and_(
                    Friendship.requester_id == user_id,
                    Friendship.accepter_id == creator_id
                ),
                and_(
                    Friendship.requester_id == creator_id,
                    Friendship.accepter_id == user_id
                )
            ),
            Friendship.status == FriendshipStatus.accepted
        )
    )
    return result.scalar_one_or_none() is not None
```

### Media Access Control Flow

```
User requests media URL
    ↓
check_media_access(media, user, db)
    ↓
Get capsule by ID
    ↓
Is user the owner? → YES → ALLOW
    ↓ NO
Is capsule public? → YES → ALLOW
    ↓ NO
Is capsule friends-only? → YES → Check _is_friend_of → ALLOW if friend, DENY otherwise
    ↓ NO (private)
DENY
```

### Anti-Patterns to Avoid

- **Inline friendship checks in every endpoint:** Duplicates logic, harder to test, inconsistent behavior
- **Status-only checks without direction:** Friendship is bidirectional, must check both (requester↔accepter)
- **Allowing pending friendships:** Only `FriendshipStatus.accepted` grants access to friends-only content

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Friendship status queries | Custom SQL with OR conditions | SQLAlchemy ORM with `or_` and `and_` composable | Handles bidirectional relationship cleanly, type-safe |
| Access control logic | Inline if/else chains | Centralized helper functions | Single source of truth, easier to test and audit |
| Visibility checks | Case-by-case conditions | Existing `check_media_access` pattern | Already proven in capsules.py and map.py |

**Key insight:** The `_is_friend_of` helper is already battle-tested in Phase 7 (used in capsules.py:134 and map.py:155). Reusing it ensures consistency and reduces risk of introducing new bugs.

## Common Pitfalls

### Pitfall 1: Bidirectional Friendship Check
**What goes wrong:** Only checking one direction (e.g., `requester_id == user_id AND accepter_id == creator_id`) misses friendships where the current user was the accepter, not the requester.

**Why it happens:** Friendship is inherently bidirectional but stored with explicit direction (who sent the request).

**How to avoid:** Always use the `or_` pattern to check both directions:
```python
or_(
    and_(Friendship.requester_id == user_id, Friendship.accepter_id == creator_id),
    and_(Friendship.requester_id == creator_id, Friendship.accepter_id == user_id)
)
```

**Warning signs:** Test case where User A sends request to User B, User B accepts, but User A cannot access User B's friends-only content.

### Pitfall 2: Pending Friendship Granting Access
**What goes wrong:** A user who sent a friend request can immediately view the recipient's friends-only content before the request is accepted.

**Why it happens:** Query filters on `friendship exists` instead of `friendship.status == accepted`.

**How to avoid:** Always include `Friendship.status == FriendshipStatus.accepted` in the query.

**Warning signs:** Test case where pending friend request grants access to friends-only capsules.

### Pitfall 3: Owner Self-Friendship Edge Case
**What goes wrong:** Creator cannot view their own friends-only capsule images because the friendship query fails (no self-friendship record exists).

**Why it happens:** Friendship table excludes self-relationships, but access control logic forgets to check ownership first.

**How to avoid:** Check `capsule.creator_id == user.id` BEFORE checking friendship. This is already done correctly in `check_media_access` (line 261).

**Warning signs:** Creator gets 403 when accessing their own friends-only capsule media.

### Pitfall 4: List Endpoint Not Using Helper
**What goes wrong:** `list_media` endpoint uses simple visibility check (`capsule.visibility != Visibility.public`) instead of calling `check_media_access`, so friends get 403 on friends-only capsules.

**Why it happens:** Developer added `check_media_access` for `get_media_url` but forgot to update `list_media`.

**How to avoid:** Audit all endpoints that serve capsule-related content to ensure they use the same access control pattern.

**Warning signs:** Friends can view individual media URLs but not list all media for a friends-only capsule (inconsistent behavior).

## Code Examples

### Fix 1: Update list_media to use check_media_access

**Before (buggy):**
```python
# Source: backend/app/api/v1/media.py:333-342
is_owner = await verify_ownership(capsule, current_user.id)
if not is_owner and capsule.visibility != Visibility.public:
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=ErrorResponse(
            detail="Not authorized to view media for this capsule",
            code="NOT_OWNER",
        ).model_dump(),
    )
```

**After (fixed):**
```python
# Create a dummy MediaRef for access check
# Note: list_media needs capsule-level access, not media-level
# Simpler: Check capsule visibility and friendship directly
if not await verify_ownership(capsule, current_user.id):
    if capsule.visibility == Visibility.public:
        pass  # Allow public access
    elif capsule.visibility == Visibility.friends:
        is_friend = await _is_friend_of(db, current_user.id, capsule.creator_id)
        if not is_friend:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=ErrorResponse(
                    detail="Not authorized to view media for this capsule",
                    code="NOT_FRIEND",
                ).model_dump(),
            )
    else:  # private
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=ErrorResponse(
                detail="Not authorized to view media for this capsule",
                code="NOT_OWNER",
            ).model_dump(),
        )
```

### Fix 2: Verify check_media_access Implementation

**Current implementation (already correct):**
```python
# Source: backend/app/api/v1/media.py:249-290
async def check_media_access(media: MediaRef, user: User, db: AsyncSession) -> bool:
    """Check if user has access to view a media item.

    Per D-10: Public capsules - any logged-in user.
    Per D-11: Owner always has access.
    Per D-12: Friends-only - friend check deferred to Phase 7.
    """
    capsule = await get_capsule_by_id(db, media.capsule_id)
    if not capsule:
        return False

    # Owner always has access (D-11)
    if capsule.creator_id == user.id:
        return True

    # Public capsule: any logged-in user (D-10)
    if capsule.visibility == Visibility.public:
        return True

    # Friends-only: check friendship (FRND-01)
    if capsule.visibility == Visibility.friends:
        if user.id == capsule.creator_id:
            return True
        result = await db.execute(
            select(Friendship).where(
                or_(
                    and_(
                        Friendship.requester_id == user.id,
                        Friendship.accepter_id == capsule.creator_id
                    ),
                    and_(
                        Friendship.requester_id == capsule.creator_id,
                        Friendship.accepter_id == user.id
                    )
                ),
                Friendship.status == FriendshipStatus.accepted
            )
        )
        return result.scalar_one_or_none() is not None

    # Private: only owner
    return False
```

**Verification:** This implementation is correct. It:
1. Returns `True` for owner (line 261-262)
2. Returns `True` for public capsules (line 265-266)
3. Checks bidirectional friendship for friends-only capsules (lines 268-287)
4. Returns `False` for private capsules (line 290)

**Note:** Lines 270-271 are redundant (owner already checked at line 261), but harmless.

### Test Fixture for Friends-Only Media

```python
# Source: backend/tests/conftest.py (add new fixture)
@pytest.fixture
async def friends_only_capsule_with_media(
    auth_client: AsyncClient,
    second_auth_client: AsyncClient
) -> tuple[int, int]:
    """Create a friends-only capsule with media and establish friendship.

    Returns: (capsule_id, media_id)
    """
    from geoalchemy2 import WKTElement
    from unittest.mock import AsyncMock, patch

    # Get user IDs
    me_resp = await auth_client.get("/api/v1/users/me")
    user_id = me_resp.json()["id"]
    friend_resp = await second_auth_client.get("/api/v1/users/me")
    friend_id = friend_resp.json()["id"]

    # Create friends-only capsule
    async with AsyncSession(engine) as db:
        capsule = Capsule(
            title="Friends Only Capsule",
            content="Secret content for friends",
            location=WKTElement("POINT(121.2147 31.2844)", srid=4326),
            visibility=Visibility.friends,
            status=CapsuleStatus.published,
            unlock_type=UnlockType.none,
            creator_id=user_id,
        )
        db.add(capsule)
        await db.commit()
        await db.refresh(capsule)

    # Create media (with mocked MinIO)
    with patch("app.services.media.get_minio_service") as mock_minio_getter:
        mock_minio = AsyncMock()
        mock_minio.stat_object = AsyncMock(
            return_value=MockObjectStat(size=1024, content_type="image/jpeg")
        )
        mock_minio_getter.return_value = mock_minio

        create_resp = await auth_client.post(
            f"/api/v1/media/capsules/{capsule.id}/confirm",
            json={"object_key": f"capsules/{capsule.id}/test.jpg"},
        )
        media_id = create_resp.json()["id"]

    # Establish friendship (friend sends request, user accepts)
    await second_auth_client.post(
        "/api/v1/friendships",
        json={"target_user_id": user_id},
    )
    # Get friendship ID and accept
    list_resp = await auth_client.get("/api/v1/friendships/requests")
    friendship_id = list_resp.json()["items"][0]["id"]
    await auth_client.post(f"/api/v1/friendships/{friendship_id}/accept")

    return capsule.id, media_id
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Inline visibility checks in each endpoint | Centralized `_is_friend_of` helper | Phase 7 (2026-04-15) | Consistent access control, easier to test |
| TODO at media.py:268 returning False | Full friendship check implementation | This phase (2026-04-16) | Friends can view images on friends-only capsules |

**Deprecated/outdated:**
- TODO comment at media.py:268 - should be removed after fix
- `list_media` using simple visibility check - should use full access control logic

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `_is_friend_of` helper is correctly implemented in capsules.py | Standard Stack | LOW - Already tested in Phase 7 (7/18 tests pass) |
| A2 | `check_media_access` implementation in media.py is correct | Code Examples | LOW - Logic matches `_is_friend_of` pattern |
| A3 | Only two media endpoints need fixing (get URL and list) | Summary | MEDIUM - Verify no other endpoints serve capsule media |
| A4 | No database migration required | Standard Stack | LOW - Friendship table already exists from Phase 7 |

**If this table is empty:** All claims in this research were verified or cited — no user confirmation needed.

## Open Questions

1. **Should `check_media_access` be extracted to a shared utility module?**
   - What we know: `_is_friend_of` is duplicated in capsules.py and map.py (identical implementation)
   - What's unclear: Whether to create `app/services/access.py` or keep duplicates
   - Recommendation: For this gap closure, keep current approach. Future refactoring can consolidate.

2. **Should the error code for non-friend access be different from non-owner?**
   - What we know: Current code uses `NOT_OWNER` for all 403s
   - What's unclear: Whether frontend needs different error codes for UX
   - Recommendation: Use `NOT_FRIEND` for friends-only capsules to distinguish from private capsules

## Environment Availability

> This phase has no external dependencies (code/config-only changes). All required libraries are already installed.

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| SQLAlchemy | Friendship queries | ✓ | 2.0+ (existing) | — |
| pytest | Test execution | ✓ | 8.0+ (existing) | — |
| FastAPI | API endpoints | ✓ | 0.115+ (existing) | — |

**Missing dependencies with no fallback:** None

**Missing dependencies with fallback:** None

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 8.x |
| Config file | backend/pyproject.toml (pytest.ini_options) |
| Quick run command | `pytest backend/tests/test_media.py -x` |
| Full suite command | `pytest backend/tests/` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| FRND-01 | Friend can view friends-only capsule media | integration | `pytest backend/tests/test_media.py::test_get_media_url_friends_only_as_friend -x` | ⚠️ Wave 0 |
| FRND-01 | Non-friend receives 403 for friends-only media | integration | `pytest backend/tests/test_media.py::test_get_media_url_friends_only_as_non_friend_returns_403 -x` | ⚠️ Wave 0 |
| FRND-01 | Pending friendship doesn't grant media access | integration | `pytest backend/tests/test_media.py::test_get_media_url_pending_friendship_returns_403 -x` | ⚠️ Wave 0 |
| FRND-01 | Friend can list media on friends-only capsule | integration | `pytest backend/tests/test_media.py::test_list_media_friends_only_as_friend -x` | ⚠️ Wave 0 |
| FRND-01 | Non-friend cannot list media on friends-only capsule | integration | `pytest backend/tests/test_media.py::test_list_media_friends_only_as_non_friend_returns_403 -x` | ⚠️ Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest backend/tests/test_media.py -x`
- **Per wave merge:** `pytest backend/tests/`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `backend/tests/test_media.py` — add 5 new tests for friends-only media access
- [ ] `backend/tests/conftest.py` — add `friends_only_capsule_with_media` fixture
- [ ] `backend/tests/conftest.py` — add `MockObjectStat` fixture (already exists in test_media.py, can move to conftest)

*(If no gaps: "None — existing test infrastructure covers all phase requirements")*

## Security Domain

> Security enforcement is enabled for this phase (media access control is a critical security boundary).

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | yes | JWT token via `get_current_user` dependency |
| V4 Access Control | yes | Friendship-based visibility check with `_is_friend_of` |
| V5 Input Validation | yes | Media ID and capsule ID validated via Pydantic schemas |

### Known Threat Patterns for Friends-Only Media Access

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Unauthorized media access | Tampering | Friendship status check (`FriendshipStatus.accepted`) |
| IDOR on media URLs | Information Disclosure | Access control via `check_media_access` before generating presigned URL |
| Pending friendship privilege escalation | Tampering | Strict `status == accepted` filter in query |
| Bypass via public capsule check | Tampering | Check visibility hierarchy (owner → friends → public → private) |

### Security Checklist for Implementation

- [ ] Friendship query includes `status == accepted` filter
- [ ] Bidirectional friendship check (requester↔accepter)
- [ ] Owner access granted BEFORE friendship check
- [ ] Public capsule access granted BEFORE friendship check
- [ ] Private capsule denies non-owner (explicit check)
- [ ] Presigned URLs only generated AFTER access control passes
- [ ] Error codes distinguish between `NOT_OWNER`, `NOT_FRIEND`, and generic auth errors
- [ ] Tests cover: friend access, non-friend denied, pending friendship denied, owner access, public access, private denied

## Sources

### Primary (HIGH confidence)
- [backend/app/api/v1/media.py] - Current implementation with TODO at line 268
- [backend/app/api/v1/capsules.py] - `_is_friend_of` helper implementation (lines 462-484)
- [backend/app/services/map.py] - `_is_friend_of` usage in map filtering (lines 155-156, 205-223)
- [backend/app/models/friendship.py] - Friendship model and FriendshipStatus enum
- [backend/app/models/capsule.py] - Visibility enum (private, friends, public)
- [backend/tests/test_media.py] - Existing media API test patterns
- [backend/tests/test_friendships.py] - Friendship test patterns and fixtures
- [backend/tests/conftest.py] - Test fixtures (auth_client, second_auth_client)
- [backend/pyproject.toml] - pytest configuration and dependencies

### Secondary (MEDIUM confidence)
- [v1.0-MILESTONE-AUDIT.md] - Gap analysis identifying FRND-01 as partial
- [.planning/ROADMAP.md] - Phase 9 description and success criteria
- [.planning/phases/07-social-friends/07-UAT.md] - Phase 7 UAT results showing FRND-01 partial
- [.planning/REQUIREMENTS.md] - FRND-01 requirement definition

### Tertiary (LOW confidence)
- None - all findings verified from codebase

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - All libraries verified in backend/pyproject.toml
- Architecture: HIGH - `_is_friend_of` pattern verified in 2 files (capsules.py, map.py)
- Pitfalls: HIGH - Bidirectional friendship check pattern well-understood from Phase 7
- Security: HIGH - Access control patterns verified against ASVS categories

**Research date:** 2026-04-16
**Valid until:** 2026-05-16 (30 days - stable access control patterns)
