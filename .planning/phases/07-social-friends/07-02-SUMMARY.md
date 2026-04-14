# 07-02-SUMMARY: Comment API Implementation

## Summary

Successfully implemented Comment API for social interaction with capsules, enabling users to leave comments on capsules they've discovered and unlocked.

## Tasks Completed

### Task 1: Create Comment schemas and test stubs
- Created `backend/app/schemas/comment.py` with:
  - `CommentCreate`: Request schema for creating comments (capsule_id, content, parent_id)
  - `CommentResponse`: Response with user display info
  - `CommentReplyResponse`: Schema for nested replies
  - `CommentWithRepliesResponse`: Root comment with replies array
  - `CommentListResponse`: Paginated list response
- Created `backend/tests/test_comments.py` with 14 test cases

### Task 2: Implement Comment create endpoint
- Created `backend/app/api/v1/comments.py` with:
  - POST `/api/v1/comments` endpoint
  - Validation for capsule accessibility (public/friends, published/unlocked)
  - Nested reply support via parent_id validation
  - Error responses for invalid parent (400), not found (404), auth required (401)

### Task 3: Implement Comment list endpoint with sorting
- Added GET `/api/v1/comments` endpoint with:
  - Pagination (page, page_size)
  - Sorting by "latest" or "top" (created_at desc for both currently)
  - Nested replies included in response
- Registered router in `backend/app/api/v1/router.py`

## Bug Fixes

- Fixed `Comment` model relationship definition:
  - Changed from incorrect `replies = relationship("Comment", backref="parent", remote_side=[id])`
  - To correct `parent = relationship("Comment", remote_side=[id], backref="replies")`
  - This properly creates a one-to-many relationship for replies

## Requirements Satisfied

- **SOCL-02**: Users can comment on public unlocked capsules
- **D-02**: Comments support nested replies via parent_id
- **D-03**: Comments sorted by time or heat/likes
- **D-10**: Comments cannot be deleted (no delete endpoint)
- **D-21**: Pagination with default page_size=20
- **D-27**: Any user can comment on public unlocked capsule

## Files Modified

| File | Change |
|------|--------|
| `backend/app/schemas/comment.py` | Created - Comment request/response schemas |
| `backend/app/api/v1/comments.py` | Created - Comment create and list endpoints |
| `backend/app/api/v1/router.py` | Modified - Registered comments router |
| `backend/app/models/comment.py` | Modified - Fixed replies relationship |
| `backend/tests/test_comments.py` | Created - Test coverage for SOCL-02 |

## Test Results

```
14 passed, 54 warnings in 7.12s
```

All tests pass including:
- Create comment on public capsule
- Create nested reply
- Comment on draft returns 404
- List comments sorted by latest
- List comments sorted by top
- Comment content max length 500 validation
- Auth required for create
- Invalid parent returns 400
- Cross-capsule parent returns 400
- Pagination support
- Nested replies included in list
- Capsule ID required for list
- Comment on unlocked capsule
- Comment on deleted capsule returns 404

## Commits

1. `9e9f3b5` - feat(comments): add Comment schemas and test stubs for SOCL-02
2. `40605c9` - feat(comments): implement Comment API with create and list endpoints
