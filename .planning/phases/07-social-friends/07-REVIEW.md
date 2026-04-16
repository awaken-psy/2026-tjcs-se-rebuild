---
phase: 07-social-friends
reviewed: 2026-04-15T12:30:00Z
depth: standard
files_reviewed: 21
files_reviewed_list:
  - backend/app/schemas/like.py
  - backend/app/schemas/comment.py
  - backend/app/schemas/report.py
  - backend/app/schemas/friendship.py
  - backend/app/api/v1/likes.py
  - backend/app/api/v1/comments.py
  - backend/app/api/v1/reports.py
  - backend/app/api/v1/friendships.py
  - backend/app/api/v1/users.py
  - backend/app/models/friendship.py
  - backend/app/services/map.py
  - backend/app/api/v1/capsules.py
  - frontend/src/api/likes.ts
  - frontend/src/api/comments.ts
  - frontend/src/api/reports.ts
  - frontend/src/api/friends.ts
  - frontend/src/components/SocialActions.tsx
  - frontend/src/components/CommentSection.tsx
  - frontend/src/components/ReportModal.tsx
  - frontend/src/components/SearchUserModal.tsx
  - frontend/app/(tabs)/friends.tsx
findings:
  critical: 0
  warning: 4
  info: 6
  total: 10
status: issues_found
---

# Phase 7: Code Review Report

**Reviewed:** 2026-04-15T12:30:00Z
**Depth:** standard
**Files Reviewed:** 21
**Status:** issues_found

## Summary

Reviewed 21 source files across Phase 07 (social-friends) including backend schemas, API endpoints, models, services, and frontend components for social interactions (likes, comments, reports, friendships).

Overall, the codebase is well-structured with proper authentication, validation, and error handling. However, several issues were found that should be addressed:

1. A potential SQL injection vector in user search using ILIKE with unsanitized input
2. Duplicated code between backend modules (DRY violation)
3. Unused state variable in frontend component
4. Debug console.error statements left in production frontend code

## Warnings

### WR-01: Potential SQL Injection in User Search ILIKE Query

**File:** `backend/app/api/v1/users.py:34`
**Issue:** The user search endpoint uses f-string interpolation directly in the ILIKE clause: `User.display_name.ilike(f"%{query}%")`. While SQLAlchemy does escape some characters, the `%` and `_` wildcards in the user input could cause unexpected pattern matching behavior. A malicious user could craft queries like `a%` to match all names starting with 'a', or `%%%%%%%%%` to cause performance issues.
**Fix:**
```python
# Escape SQL LIKE wildcards before interpolation
from sqlalchemy import literal_column

escaped_query = query.replace("%", r"\%").replace("_", r"\_")
stmt = select(User).where(
    User.id != current_user.id,
    User.display_name.ilike(f"%{escaped_query}%", escape="\\"),
).order_by(User.display_name)
```

### WR-02: Duplicated Helper Functions in Backend Modules

**File:** `backend/app/services/map.py:191-223` and `backend/app/api/v1/capsules.py:462-498`
**Issue:** The helper functions `_is_friend_of()` and `_has_bookmarked()` are duplicated across two files with identical logic. This violates the DRY principle and creates maintenance burden - any bug fix or enhancement needs to be applied in multiple places.
**Fix:** Extract these helper functions to a shared module, e.g., `backend/app/services/visibility.py` or `backend/app/utils/visibility.py`, and import them where needed.
```python
# backend/app/services/visibility.py
async def is_friend_of(db: AsyncSession, user_id: int, creator_id: int) -> bool:
    ...

async def has_bookmarked(db: AsyncSession, user_id: int, capsule_id: int) -> bool:
    ...
```

### WR-03: Missing Client-Side Validation for Report OTHER Reason

**File:** `frontend/src/components/ReportModal.tsx:26-44`
**Issue:** The frontend allows submitting a report with "OTHER" reason even when the details field is empty. While the backend validates this and returns 422, it's better UX and reduces unnecessary API calls to validate on the client side first.
**Fix:**
```typescript
const handleSubmit = async () => {
  if (loading) return;
  // Add client-side validation
  if (selectedReason === 'OTHER' && !details.trim()) {
    setError('Please provide details for "Other" reason');
    return;
  }
  setLoading(true);
  // ... rest of the function
};
```

### WR-04: Unused State Variable in ReportModal

**File:** `frontend/src/components/ReportModal.tsx:21`
**Issue:** The `reason` state variable is declared but never used. Only `selectedReason` is used throughout the component. This is dead code that could cause confusion.
**Fix:** Remove the unused state variable:
```typescript
// Remove line 21:
// const [reason, setReason] = useState<ReportReason>('SPAM');
```

## Info

### IN-01: Debug console.error Statements in Frontend Components

**File:** Multiple frontend files
**Issue:** Multiple `console.error()` statements are present in production frontend code. While error logging is important, console statements in production can expose implementation details and should be replaced with proper error handling or a logging service.
**Files affected:**
- `frontend/src/components/CommentSection.tsx:26,40`
- `frontend/src/components/ReportModal.tsx:41`
- `frontend/src/components/SearchUserModal.tsx:37,51`
- `frontend/src/components/SocialActions.tsx:41`
- `frontend/app/(tabs)/friends.tsx:50,68,90,117`
**Fix:** Consider using a proper logging library or at minimum, guard console statements with `__DEV__`:
```typescript
if (__DEV__) {
  console.error('Failed to load comments:', error);
}
```

### IN-02: Hardcoded Friendship Request Expiry Days

**File:** `backend/app/api/v1/friendships.py:23`
**Issue:** `REQUEST_EXPIRY_DAYS = 7` is hardcoded. For flexibility, this should be configurable via environment variable or settings.
**Fix:**
```python
from app.core.config import settings

# In settings.py:
# FRIENDSHIP_REQUEST_EXPIRY_DAYS: int = 7

REQUEST_EXPIRY_DAYS = settings.FRIENDSHIP_REQUEST_EXPIRY_DAYS
```

### IN-03: Missing TypeScript Return Type in Friends API

**File:** `frontend/src/api/friends.ts:32-35`
**Issue:** The `sendFriendRequest` function returns `Promise<{ status: string }>` but this type is inline. Consider defining a proper interface for consistency with other API functions.
**Fix:**
```typescript
export interface FriendshipActionResponse {
  status: string;
}

export const sendFriendRequest = async (targetUserId: number): Promise<FriendshipActionResponse> => {
  ...
};
```

### IN-04: No Loading Indicator for Comment Section Refresh

**File:** `frontend/src/components/CommentSection.tsx:32-44`
**Issue:** When posting a new comment, the component calls `loadComments()` to refresh the list, but there's no visual indication to the user that comments are being reloaded. The `posting` state only applies to the submit button.
**Fix:** Consider showing a subtle loading indicator or using the existing `loading` state to provide feedback during refresh.

### IN-05: Missing Error Toast/User Feedback in SocialActions

**File:** `frontend/src/components/SocialActions.tsx:40-43`
**Issue:** When the like toggle fails, the error is only logged to console. The user receives no feedback that their action failed. Consider showing an alert or toast notification.
**Fix:**
```typescript
import { Alert } from 'react-native';

// In handleLikePress catch block:
catch (error) {
  console.error('Failed to toggle like:', error);
  Alert.alert('Error', 'Failed to update like. Please try again.');
}
```

### IN-06: Pagination Not Implemented in Friends Screen

**File:** `frontend/app/(tabs)/friends.tsx:39-54`
**Issue:** The `loadData` function fetches friends/requests but only loads the first page (default 20 items). For users with many friends, this won't show all of them. Consider implementing pagination or infinite scroll.
**Fix:** Implement `onEndReached` for the FlatList to load more items as the user scrolls.

---

_Reviewed: 2026-04-15T12:30:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
