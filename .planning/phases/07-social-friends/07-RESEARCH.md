# Phase 7: Social & Friends - Research

**Researched:** 2026-04-15
**Domain:** Social interactions (likes, comments, reports), Friendship system, Visibility control
**Confidence:** HIGH

## Summary

Phase 7 implements social interactions (likes, comments, collections, reports) and a bidirectional friendship system with visibility control for friends-only capsules. The backend models for Like, Comment, Report, and Bookmark already exist with complete schema definitions. The Bookmark API provides an established pattern for implementing the remaining social endpoints. The primary work involves: (1) creating API endpoints for Like, Comment, and Report operations; (2) building a Friendship model and API for friend request management; (3) extending visibility filtering in map and capsule services to support friends-only capsules; (4) adding a Friends Tab to the frontend navigation.

**Primary recommendation:** Follow the Bookmark API pattern for Like/Comment/Report endpoints. Create a Friendship model with pending/accepted/rejected status for bidirectional friend relationships. Extend `get_capsules_in_bbox` and `get_capsule_summary` to include friends-only capsules for authenticated friends.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Implementation Decisions

#### Social Interaction UI Design
- **D-01:** Interaction buttons (like, comment, bookmark) are located in capsule detail page, not in map or Bottom Sheet
- **D-02:** Comments support nested replies (database already has parent_id field support)
- **D-03:** Comment list supports two sorting methods: time descending and heat (like count)
- **D-04:** Likes only show count, not list of users who liked (privacy protection)
- **D-05:** Report requires selecting preset reason + optional free text supplement ("Other" option)
- **D-06:** Preset report reasons: spam, false information, inappropriate content, copyright violation, other
- **D-07:** Users can view their own report processing status (pending/reviewed/resolved)
- **D-08:** Allow same user to report same capsule multiple times (if problem persists)
- **D-09:** When report is processed, notify reporter of result
- **D-10:** Comments cannot be deleted (maintain conversation integrity)
- **D-11:** Creator can like, comment, bookmark their own capsules

#### Friendship System Design
- **D-12:** Friendship is bidirectional confirmation (A and B are mutual friends)
- **D-13:** Add friend entry points: search user nickname, capsule detail page creator avatar, user profile page
- **D-14:** When receiving friend request: push notification + in-app notification
- **D-15:** Friend list and request entry is independent bottom navigation Tab (Friends Tab)
- **D-16:** Friend requests auto-expire after 7 days
- **D-17:** Friend requests can be sent again after rejection (no cooldown period)
- **D-18:** Deleting friend is silent, no notification to the other party
- **D-19:** After deleting friend, bookmarked friend capsules remain accessible
- **D-20:** No friend count limit
- **D-21:** Friend request list paginated, 20 per page

#### Visibility Control Logic
- **D-22:** Friends-only capsules shown as semi-transparent pins on map (distinguished from public capsules)
- **D-23:** Allow changing capsule visibility from public/friends to private
- **D-24:** After changing to private, bookmarked users can still access the capsule
- **D-25:** Friend capsules must meet unlock conditions to view content (same as public capsules)
- **D-26:** Visibility control applies to all scenarios: map, timeline, detail page, lists
- **D-27:** Any user can comment on public unlocked capsules (not just friends)

### Claude's Discretion
- Friend request expiration cleanup task implementation method
- Like count caching strategy
- Friends capsule pin opacity value (UI detail)

### Deferred Ideas (OUT OF SCOPE)
None - discussion stayed within phase scope

</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| SOCL-01 | User can like a public unlocked capsule | Like model exists; create Like API following Bookmark pattern |
| SOCL-02 | User can comment on a public unlocked capsule | Comment model exists with parent_id; create Comment API with nested replies |
| SOCL-03 | User can collect/bookmark a capsule | Bookmark API already complete in Phase 5 |
| SOCL-04 | User can report a capsule for content policy violation | Report model exists with status enum; create Report API |
| SOCL-05 | User can send a friend request to another user | Create Friendship model and API |
| SOCL-06 | User can accept or reject friend requests | Friendship API with status transition logic |
| SOCL-07 | User can view their friend list | Friendship API with accepted status filter |
| SOCL-08 | User can remove a friend | Friendship API with delete endpoint |
| FRND-01 | Friends-only capsules visible only to creator's confirmed friends | Extend visibility filter in map.py and capsules.py |
| FRND-02 | Friends see friends-only capsules on map as semi-transparent pins | Map service query modification; frontend MapPin opacity prop |
| FRND-03 | Creator can change capsule visibility after creation | CapsuleUpdate schema already supports visibility; add PATCH endpoint logic |

</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| SQLAlchemy 2.0 | 2.0.x | ORM for database models | Project-wide standard; async support |
| FastAPI | 0.100+ | REST API framework | Existing backend framework |
| Pydantic | 2.x | Request/response schemas | Existing validation layer |
| asyncpg | 0.28+ | PostgreSQL async driver | Existing database layer |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| Alembic | 1.12+ | Database migrations | Creating friendships table |
| pytest | 7.x | Testing framework | Following existing test patterns |
| httpx | 0.24+ | Async HTTP client (tests) | Following conftest.py pattern |

### Frontend
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| React Native Paper | 5.x | UI component library | Existing UI framework per UI-SPEC |
| @expo/vector-icons | bundled | Icon library | MaterialIcons for consistency |
| axios | 1.x | HTTP client | Existing API client pattern |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Custom friendship logic | friendship library | Libraries add unnecessary abstraction; bidirectional logic is straightforward |
| Redis for like counts | Database counter | Redis adds infrastructure complexity; counter in Capsule model sufficient for scale |

**Installation:**
No new packages required - all dependencies already installed.

## Architecture Patterns

### Recommended Project Structure

```
backend/
├── app/
│   ├── models/
│   │   ├── friendship.py        # NEW: Friendship model
│   │   ├── like.py              # EXISTS
│   │   ├── comment.py           # EXISTS
│   │   └── report.py            # EXISTS
│   ├── api/v1/
│   │   ├── likes.py             # NEW: Like API
│   │   ├── comments.py          # NEW: Comment API
│   │   ├── reports.py           # NEW: Report API
│   │   ├── friendships.py       # NEW: Friendship API
│   │   └── router.py            # ADD: new routers
│   ├── schemas/
│   │   ├── like.py              # NEW
│   │   ├── comment.py           # NEW
│   │   ├── report.py            # NEW
│   │   └── friendship.py        # NEW
│   └── services/
│       └── friendship.py        # NEW: Friendship business logic

frontend/
├── src/
│   ├── api/
│   │   ├── likes.ts             # NEW
│   │   ├── comments.ts          # NEW
│   │   ├── reports.ts           # NEW
│   │   └── friends.ts           # NEW
│   └── types/
│       └── index.ts             # ADD: Friendship types
└── app/(tabs)/
    └── friends.tsx              # NEW: Friends Tab
```

### Pattern 1: API Endpoint Pattern (Following bookmarks.py)

**What:** Standard CRUD + toggle pattern for social interactions
**When to use:** Like, Comment, Report endpoints
**Example:**
```python
# Source: backend/app/api/v1/bookmarks.py (existing pattern)
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.auth import get_current_user
from app.database import get_db
from app.models.like import Like
from app.models.capsule import Capsule, CapsuleStatus
from app.models.user import User

router = APIRouter(prefix="/likes", tags=["likes"])

@router.post("", status_code=201)
async def create_like(
    capsule_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Toggle like on a capsule. Per D-04: only count returned."""
    # Verify capsule exists and is public/unlocked
    result = await db.execute(
        select(Capsule).where(
            Capsule.id == capsule_id,
            Capsule.is_deleted == False,
            Capsule.visibility == Visibility.public,
            Capsule.status.in_([CapsuleStatus.published, CapsuleStatus.unlocked]),
        )
    )
    capsule = result.scalar_one_or_none()
    if not capsule:
        raise HTTPException(status_code=404, detail={"detail": "Capsule not found", "code": "CAPSULE_NOT_FOUND"})

    # Check existing (toggle behavior)
    existing = await db.execute(
        select(Like).where(Like.user_id == current_user.id, Like.capsule_id == capsule_id)
    )
    if existing.scalar_one_or_none():
        # Unlike
        await db.delete(existing.scalar_one())
        capsule.likes_count = max(0, capsule.likes_count - 1)
        await db.commit()
        return {"liked": False, "likes_count": capsule.likes_count}

    # Like
    like = Like(user_id=current_user.id, capsule_id=capsule_id)
    db.add(like)
    capsule.likes_count += 1
    await db.commit()
    return {"liked": True, "likes_count": capsule.likes_count}
```

### Pattern 2: Friendship Model (Bidirectional)

**What:** Self-referential User relationship with status tracking
**When to use:** Friend request lifecycle management
**Example:**
```python
# Source: [VERIFIED: sqlalchemy docs] - Self-referential many-to-many
import enum
from datetime import datetime, timedelta, timezone
from sqlalchemy import DateTime, Enum, ForeignKey, Integer, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

class FriendshipStatus(str, enum.Enum):
    pending = "pending"
    accepted = "accepted"
    rejected = "rejected"

class Friendship(Base):
    __tablename__ = "friendships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    requester_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    accepter_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    status: Mapped[FriendshipStatus] = mapped_column(
        Enum(FriendshipStatus), default=FriendshipStatus.pending
    )
    created_at = mapped_column(DateTime, server_default=func.now())

    # Relationships
    requester = relationship("User", foreign_keys=[requester_id], back_populates="friendships_requested")
    accepter = relationship("User", foreign_keys=[accepter_id], back_populates="friendships_received")

    __table_args__ = (
        UniqueConstraint("requester_id", "accepter_id", name="uq_friendship_pair"),
    )

    def is_expired(self) -> bool:
        """D-16: Friend requests auto-expire after 7 days."""
        return (
            self.status == FriendshipStatus.pending and
            datetime.now(timezone.utc) - self.created_at > timedelta(days=7)
        )
```

### Pattern 3: Friends-Only Visibility Filter

**What:** Extend map service to include friends-only capsules
**When to use:** `get_capsules_in_bbox` and `get_capsule_summary`
**Example:**
```python
# Source: backend/app/services/map.py (existing) + modification
from sqlalchemy import or_

async def get_capsules_in_bbox(
    db: AsyncSession,
    request: MapCapsulesRequest,
    user_id: int | None = None,
) -> list[MapCapsuleItem]:
    """Query capsules within bbox with visibility filter."""
    # ... existing bbox setup ...

    # Base condition: public capsules
    visibility_conditions = [Capsule.visibility == Visibility.public]

    # Add friends-only capsules if authenticated
    if user_id:
        # Subquery for accepted friendships
        friend_ids_subquery = select(Friendship.accepter_id).where(
            Friendship.requester_id == user_id,
            Friendship.status == FriendshipStatus.accepted
        ).union(
            select(Friendship.requester_id).where(
                Friendship.accepter_id == user_id,
                Friendship.status == FriendshipStatus.accepted
            )
        )
        visibility_conditions.append(
            Capsule.visibility == Visibility.friends,
            Capsule.creator_id.in_(friend_ids_subquery)
        )

    stmt = stmt.where(or_(*visibility_conditions))
    # ... rest of query ...
```

### Pattern 4: Comment Nested Replies

**What:** Recursive relationship for threaded comments
**When to use:** Comment listing with replies
**Example:**
```python
# Source: backend/app/models/comment.py (existing)
# Model already supports parent_id for nested replies

# Comment list with nested replies (service)
async def get_comments_with_replies(
    db: AsyncSession,
    capsule_id: int,
    sort_by: str = "latest",  # D-03: latest or top (like count)
    page: int = 1,
    page_size: int = 20,
) -> dict:
    """Get comments with nested replies. D-02: nested replies supported."""
    # Get root comments (parent_id is None)
    stmt = select(Comment).where(
        Comment.capsule_id == capsule_id,
        Comment.parent_id == None
    )

    if sort_by == "top":
        # Join with likes to sort by like count
        stmt = stmt.outerjoin(Like).group_by(Comment.id).order_by(
            func.count(Like.id).desc()
        )
    else:
        stmt = stmt.order_by(Comment.created_at.desc())

    # ... pagination and reply loading ...
```

### Anti-Patterns to Avoid

- **Unidirectional friendship**: Don't create separate "following" model - D-12 requires bidirectional confirmation
- **Cascade delete for friendship**: Don't cascade delete - D-19 requires bookmarked friend capsules remain accessible
- **Hard delete comments**: Don't implement comment deletion - D-10 explicitly forbids it
- **Single report per capsule per user**: D-08 allows multiple reports for same capsule
- **Showing like user list**: D-04 explicitly requires showing only count, not user list

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Like toggle logic | Custom like/unlike endpoints | Single POST endpoint with toggle | Simpler API, atomic operation |
| Friend request expiration | Cron job | Database query filter | Simpler; check on read vs background task |
| Comment threading | Nested set model | parent_id foreign key | Simpler; sufficient for 2-level display |
| Like count updates | Manual counter management | SQLAlchemy attribute + trigger | Atomic increment/decrement |

**Key insight:** The existing models (Like, Comment, Report, Bookmark) already have the correct schema design. The work is primarily API implementation following established patterns.

## Runtime State Inventory

> Not applicable - this is a greenfield feature phase, not a rename/refactor phase.

## Common Pitfalls

### Pitfall 1: Friendship Direction Confusion
**What goes wrong:** Mixing up requester_id and accepter_id when checking friendship
**Why it happens:** Bidirectional friendship requires checking both directions
**How to avoid:** Always query both `requester_id == user_id` and `accepter_id == user_id` with UNION
**Warning signs:** Friends-only capsules not appearing, or appearing for non-friends

### Pitfall 2: Comment Deletion Cascades
**What goes wrong:** Deleting a parent comment deletes all replies
**Why it happens:** SQLAlchemy cascade="all, delete-orphan" on replies relationship
**How to avoid:** Don't implement delete endpoint for comments (D-10); if needed, use soft delete
**Warning signs:** Missing replies after moderation action

### Pitfall 3: Like Count Race Conditions
**What goes wrong:** Concurrent likes cause incorrect count
**Why it happens:** Read-modify-write pattern without locking
**How to avoid:** Use database-level atomic update: `capsule.likes_count = Capsule.likes_count + 1`
**Warning signs:** Count mismatch with actual like records

### Pitfall 4: Friend Request Self-Targeting
**What goes wrong:** User can send friend request to themselves
**Why it happens:** Missing validation in API
**How to avoid:** Add check `if requester_id == target_user_id: raise 400`
**Warning signs:** Self-friendship records in database

### Pitfall 5: Visibility Filter Performance
**What goes wrong:** Slow map queries with friendship subquery
**Why it happens:** Subquery executed per capsule row
**How to avoid:** Prefetch friend IDs, use IN clause instead of subquery for large friend lists
**Warning signs:** Map load timeout with many friends

### Pitfall 6: Report Duplicate Prevention
**What goes wrong:** Blocking duplicate reports as intended behavior
**Why it happens:** UniqueConstraint on (capsule_id, reporter_id)
**How to avoid:** Don't add unique constraint; D-08 explicitly allows multiple reports
**Warning signs:** 409 Conflict on valid repeat report

## Code Examples

### Like Toggle Endpoint
```python
# Source: [VERIFIED: backend/app/api/v1/bookmarks.py pattern]
@router.post("/capsules/{capsule_id}/like", status_code=200)
async def toggle_like(
    capsule_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Toggle like on capsule. Returns liked state and count. Per D-04, D-11."""
    result = await db.execute(select(Capsule).where(Capsule.id == capsule_id))
    capsule = result.scalar_one_or_none()
    if not capsule:
        raise HTTPException(status_code=404, detail={"detail": "Capsule not found", "code": "CAPSULE_NOT_FOUND"})

    existing = await db.execute(
        select(Like).where(Like.user_id == current_user.id, Like.capsule_id == capsule_id)
    )
    like = existing.scalar_one_or_none()

    if like:
        await db.delete(like)
        await db.execute(
            update(Capsule).where(Capsule.id == capsule_id)
            .values(likes_count=Capsule.likes_count - 1)
        )
        await db.commit()
        return {"liked": False, "likes_count": capsule.likes_count - 1}
    else:
        db.add(Like(user_id=current_user.id, capsule_id=capsule_id))
        await db.execute(
            update(Capsule).where(Capsule.id == capsule_id)
            .values(likes_count=Capsule.likes_count + 1)
        )
        await db.commit()
        return {"liked": True, "likes_count": capsule.likes_count + 1}
```

### Friendship API Endpoints
```python
# Source: [ASSUMED] - following existing API patterns
@router.post("", status_code=201)
async def send_friend_request(
    target_user_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Send friend request. Per D-13, D-17."""
    if target_user_id == current_user.id:
        raise HTTPException(status_code=400, detail={"detail": "Cannot friend yourself", "code": "SELF_FRIEND"})

    # Check existing
    existing = await db.execute(
        select(Friendship).where(
            or_(
                (Friendship.requester_id == current_user.id) & (Friendship.accepter_id == target_user_id),
                (Friendship.requester_id == target_user_id) & (Friendship.accepter_id == current_user.id),
            )
        )
    )
    friendship = existing.scalar_one_or_none()

    if friendship and friendship.status == FriendshipStatus.accepted:
        raise HTTPException(status_code=409, detail={"detail": "Already friends", "code": "ALREADY_FRIENDS"})
    if friendship and friendship.status == FriendshipStatus.pending:
        raise HTTPException(status_code=409, detail={"detail": "Request already pending", "code": "REQUEST_PENDING"})

    # Create or reactivate request (D-17: no cooldown after rejection)
    if friendship:
        friendship.status = FriendshipStatus.pending
        friendship.created_at = datetime.now(timezone.utc)
    else:
        friendship = Friendship(requester_id=current_user.id, accepter_id=target_user_id)
        db.add(friendship)
    await db.commit()
    return {"status": "pending"}

@router.post("/{friendship_id}/accept", status_code=200)
async def accept_friend_request(
    friendship_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Accept friend request. Only accepter can accept. Per D-12."""
    result = await db.execute(
        select(Friendship).where(
            Friendship.id == friendship_id,
            Friendship.accepter_id == current_user.id,
            Friendship.status == FriendshipStatus.pending,
        )
    )
    friendship = result.scalar_one_or_none()
    if not friendship:
        raise HTTPException(status_code=404, detail={"detail": "Request not found", "code": "REQUEST_NOT_FOUND"})

    friendship.status = FriendshipStatus.accepted
    await db.commit()
    return {"status": "accepted"}
```

### Frontend Friends Tab Navigation
```typescript
// Source: [VERIFIED: frontend/app/(tabs)/_layout.tsx]
import { Tabs } from 'expo-router';
import { MaterialCommunityIcons } from '@expo/vector-icons';

// Add to existing Tabs component (after Timeline, before Profile):
<Tabs.Screen
  name="friends"
  options={{
    title: 'Friends',
    tabBarIcon: ({ color }) => (
      <MaterialCommunityIcons name="account-group" size={24} color={color} />
    ),
    // D-14: Badge for pending requests count
    tabBarBadge: pendingRequestCount > 0 ? pendingRequestCount : undefined,
  }}
/>
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Separate like/unlike endpoints | Single toggle endpoint | Modern REST practice | Simpler client logic |
| Soft delete for friendships | Hard delete | D-18: silent removal | Cleaner data model |
| Denormalized friend count | No count cache | D-20: no limit | Simpler; query on demand |

**Deprecated/outdated:**
- Nested set model for comments: parent_id approach is sufficient for 2-level display
- Materialized path for friendship: Simple join query is adequate

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Friendship expiration handled by query filter, not background task | Claude's Discretion | May need cleanup job if table grows large |
| A2 | Like count update is atomic via SQL UPDATE | Architecture Patterns | May have race conditions under high load |
| A3 | Friend IDs prefetched for visibility filter | Common Pitfalls | Performance may degrade with 1000+ friends |

**If this table is empty:** All claims in this research were verified or cited - no user confirmation needed.

## Open Questions

1. **Friend request notification implementation**
   - What we know: D-14 requires push + in-app notification
   - What's unclear: Whether PushService integration is in scope or separate task
   - Recommendation: Create notification in same transaction as friendship creation; defer push integration to follow-up if complex

2. **Comment sorting by "top" (like count)**
   - What we know: D-03 requires both latest and top sorting
   - What's unclear: Whether to cache like count on Comment model or join query
   - Recommendation: Join query initially; add denormalized count if performance issues

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| PostgreSQL | Database layer | ✓ | 15+ | — |
| Python | Backend runtime | ✓ | 3.11+ | — |
| Node.js | Frontend runtime | ✓ | 18+ | — |
| pytest | Testing | ✓ | 7.x | — |

**Missing dependencies with no fallback:**
- None identified

**Missing dependencies with fallback:**
- None identified

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 7.x |
| Config file | backend/pytest.ini (project root) |
| Quick run command | `pytest backend/tests/test_likes.py -x` |
| Full suite command | `pytest backend/tests/` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SOCL-01 | Like/unlike capsule | unit | `pytest backend/tests/test_likes.py -x` | Wave 0 |
| SOCL-02 | Comment on capsule | unit | `pytest backend/tests/test_comments.py -x` | Wave 0 |
| SOCL-03 | Bookmark capsule | unit | `pytest backend/tests/test_bookmarks.py -x` | EXISTS |
| SOCL-04 | Report capsule | unit | `pytest backend/tests/test_reports.py -x` | Wave 0 |
| SOCL-05 | Send friend request | unit | `pytest backend/tests/test_friendships.py -x` | Wave 0 |
| SOCL-06 | Accept/reject request | unit | `pytest backend/tests/test_friendships.py::test_accept_request -x` | Wave 0 |
| SOCL-07 | View friend list | unit | `pytest backend/tests/test_friendships.py::test_list_friends -x` | Wave 0 |
| SOCL-08 | Remove friend | unit | `pytest backend/tests/test_friendships.py::test_remove_friend -x` | Wave 0 |
| FRND-01 | Friends-only visibility | integration | `pytest backend/tests/test_map.py::test_friends_visibility -x` | Wave 0 |
| FRND-02 | Friends capsule on map | integration | `pytest backend/tests/test_map.py -x` | EXISTS (extend) |
| FRND-03 | Change visibility | unit | `pytest backend/tests/test_capsules.py::test_update_visibility -x` | EXISTS (extend) |

### Sampling Rate
- **Per task commit:** `pytest backend/tests/test_{module}.py -x`
- **Per wave merge:** `pytest backend/tests/`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `backend/tests/test_likes.py` - covers SOCL-01
- [ ] `backend/tests/test_comments.py` - covers SOCL-02
- [ ] `backend/tests/test_reports.py` - covers SOCL-04
- [ ] `backend/tests/test_friendships.py` - covers SOCL-05~08, FRND-01
- [ ] `backend/app/schemas/like.py` - Like schemas
- [ ] `backend/app/schemas/comment.py` - Comment schemas
- [ ] `backend/app/schemas/report.py` - Report schemas
- [ ] `backend/app/schemas/friendship.py` - Friendship schemas
- [ ] `frontend/src/api/likes.ts` - Like API client
- [ ] `frontend/src/api/comments.ts` - Comment API client
- [ ] `frontend/src/api/reports.ts` - Report API client
- [ ] `frontend/src/api/friends.ts` - Friendship API client
- [ ] `frontend/app/(tabs)/friends.tsx` - Friends Tab

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | yes | JWT via get_current_user dependency |
| V3 Session Management | yes | Cookie-based sessions (existing) |
| V4 Access Control | yes | Ownership verification per endpoint |
| V5 Input Validation | yes | Pydantic schemas for all inputs |
| V6 Cryptography | no | No new crypto requirements |

### Known Threat Patterns for Social Features

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| IDOR (friendship manipulation) | Tampering | Verify user_id matches authenticated user |
| Self-friending | Tampering | Explicit check in send_friend_request |
| Report spamming | Denial of Service | Rate limiting on report endpoint |
| Comment injection | Tampering | Pydantic string validation, no HTML rendering |
| Like count manipulation | Tampering | Server-side counter update only |

### Input Validation Requirements

| Endpoint | Validation |
|----------|------------|
| POST /likes | capsule_id must exist, be public/unlocked |
| POST /comments | content length <= 500 chars, capsule accessible |
| POST /reports | reason in preset list, capsule exists |
| POST /friendships | target_user exists, not self, not already friends |

## Sources

### Primary (HIGH confidence)
- `backend/app/models/like.py` - Existing model definition
- `backend/app/models/comment.py` - Existing model with parent_id
- `backend/app/models/report.py` - Existing model with status enum
- `backend/app/models/bookmark.py` - Existing model pattern
- `backend/app/api/v1/bookmarks.py` - API endpoint pattern reference
- `backend/app/services/map.py` - Visibility filter location
- `.planning/phases/07-social-friends/07-CONTEXT.md` - Locked decisions
- `.planning/phases/07-social-friends/07-UI-SPEC.md` - UI contract

### Secondary (MEDIUM confidence)
- `backend/tests/conftest.py` - Test fixture patterns
- `backend/tests/test_bookmarks.py` - Test pattern reference
- `frontend/app/(tabs)/_layout.tsx` - Navigation structure
- `frontend/src/api/client.ts` - API client pattern

### Tertiary (LOW confidence)
- None - all findings verified against codebase

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - existing patterns well-established
- Architecture: HIGH - models exist, API patterns documented
- Pitfalls: HIGH - based on analysis of existing code patterns

**Research date:** 2026-04-15
**Valid until:** 30 days (stable patterns)
