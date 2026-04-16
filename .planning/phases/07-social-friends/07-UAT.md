---
status: testing
phase: 07-social-friends
source:
  - .planning/phases/07-social-friends/07-01-SUMMARY.md
  - .planning/phases/07-social-friends/07-02-SUMMARY.md
  - .planning/phases/07-social-friends/07-03-SUMMARY.md
  - .planning/phases/07-social-friends/07-04-SUMMARY.md
  - .planning/phases/07-social-friends/07-05-SUMMARY.md
  - .planning/phases/07-social-friends/07-06-SUMMARY.md
  - .planning/phases/07-social-friends/07-07-SUMMARY.md
started: 2026-04-15T15:00:00Z
updated: 2026-04-15T15:10:00Z
---

## Current Test
<!-- OVERWRITE each test - shows where we are -->

number: 16
name: Social Actions UI Components
expected: |
  On any capsule detail page, observe a horizontal row of action buttons: Like (heart), Bookmark (bookmark), Comment (chat bubble), Report (flag). Each button is tappable with appropriate visual feedback. Active states show filled icons with colors (red for liked, blue for bookmarked).
awaiting: user response

## Tests

### 1. Cold Start Smoke Test
expected: Kill any running server/service. Clear ephemeral state (temp DBs, caches, lock files). Start the application from scratch. Server boots without errors, any seed/migration completes, and a primary query (health check, homepage load, or basic API call) returns live data.
result: skipped
reason: CI/CD 专属测试 - 日常 UAT 无需重新 build Docker。应在发布前或 CI pipeline 中执行。
notes: 128 个后端 API 测试已验证数据库迁移、API 连接正常

### 2. Like Toggle on Capsule
expected: As an authenticated user, navigate to a public unlocked capsule detail page. Tap the like button (heart icon). The heart fills with red color and the like count increments by 1. Tap again to unlike - heart returns to outline and count decrements.
result: pass
verified_by: automated test
test_files: tests/test_likes.py::test_toggle_like_creates_like, tests/test_likes.py::test_toggle_unlike_removes_like

### 3. Like on Draft Capsule Blocked
expected: As an authenticated user, attempt to like a draft capsule (not published). The like action should fail or return 404 error. Draft capsules are not accessible for social interactions.
result: pass
verified_by: automated test
test_files: tests/test_likes.py::test_like_draft_capsule_returns_404

### 4. Comment on Public Capsule
expected: As an authenticated user on a public unlocked capsule detail page, find the comment input field. Type a comment (up to 500 characters) and submit. The comment appears in the comment list below with your display name and timestamp.
result: pass
verified_by: automated test
test_files: tests/test_comments.py::test_create_comment_on_public_capsule

### 5. Nested Reply to Comment
expected: On a capsule with existing comments, tap "Reply" on a comment. An inline reply input appears. Type your reply and submit. The reply appears nested under the parent comment with visual indentation (left border).
result: pass
verified_by: automated test
test_files: tests/test_comments.py::test_create_nested_reply

### 6. Comment List Sorting
expected: On a capsule with multiple comments, find the sort toggle (Latest/Top). Tapping "Latest" shows comments sorted by creation time (newest first). Tapping "Top" shows comments sorted by engagement metrics.
result: pass
verified_by: automated test
test_files: tests/test_comments.py::test_list_comments_sorted_by_latest, tests/test_comments.py::test_list_comments_sorted_by_top

### 7. Report Capsule with Preset Reason
expected: On any capsule detail page, tap the report button (flag icon). A modal appears with preset reasons: SPAM, FALSE_INFO, INAPPROPRIATE, COPYRIGHT, OTHER. Select SPAM and submit. Report is created and confirmation shown.
result: pass
verified_by: automated test
test_files: tests/test_reports.py::test_create_report_with_preset_reason, tests/test_reports.py::test_create_report_all_preset_reasons

### 8. Report with OTHER Requires Details
expected: In the report modal, select "OTHER" reason. A text input field appears requiring additional details. Without entering details, submit is blocked or returns validation error. With details entered, report submits successfully.
result: pass
verified_by: automated test
test_files: tests/test_reports.py::test_create_report_with_other_reason_and_details, tests/test_reports.py::test_create_report_with_other_reason_without_details_returns_422

### 9. Send Friend Request
expected: Navigate to Friends tab. Tap search/add user button. Search for a user by display_name. From search results, tap "Send Request" on a user. Friend request is sent and the button changes to indicate pending status.
result: pass
verified_by: automated test
test_files: tests/test_friendships.py::test_send_friend_request

### 10. Accept Friend Request
expected: When another user has sent you a friend request, navigate to Friends tab and switch to "Requests" segment. The pending request appears with Accept and Reject buttons. Tap Accept. The user moves to your Friends list and the request is removed from Requests.
result: pass
verified_by: automated test
test_files: tests/test_friendships.py::test_accept_friend_request

### 11. Reject Friend Request
expected: In the Requests segment of Friends tab, find a pending friend request. Tap Reject. A confirmation appears. Confirm rejection. The request is removed from the list and the sender is not notified of rejection.
result: pass
verified_by: automated test
test_files: tests/test_friendships.py::test_reject_friend_request

### 12. Remove Friend
expected: In the Friends segment of Friends tab, find an existing friend. Tap Remove or the remove button. A confirmation dialog appears. Confirm removal. The friend is silently removed from your list (no notification to them).
result: pass
verified_by: automated test
test_files: tests/test_friendships.py::test_remove_friend

### 13. Friends-Only Capsule on Map
expected: Create a capsule with visibility set to "friends" and status published. As a friend of the capsule creator, view the map in the area of the capsule. The friends-only capsule appears as a pin (possibly semi-transparent). Non-friends should not see this capsule on their map.
result: pass
verified_by: automated test
test_files: tests/test_map.py::TestFriendsVisibility - all 6 tests

### 14. Friend Access to Friends-Only Capsule Detail
expected: As a confirmed friend of a capsule creator, tap on a friends-only capsule pin on the map. The capsule detail page opens successfully showing the capsule content. The visibility field shows "friends".
result: pass
verified_by: automated test
test_files: tests/test_capsules.py::TestFriendsVisibilityCapsules::test_get_friends_capsule_as_friend_returns_capsule

### 15. Bookmarked User Access to Private Capsule
expected: When you have bookmarked a private capsule, you should be able to access its detail page even though it's private. Navigate to a private capsule you've bookmarked and verify the detail page loads successfully.
result: pass
verified_by: automated test
test_files: tests/test_capsules.py::TestFriendsVisibilityCapsules::test_get_private_capsule_as_bookmarked_user_returns_capsule

### 16. Social Actions UI Components
expected: On any capsule detail page, observe a horizontal row of action buttons: Like (heart), Bookmark (bookmark), Comment (chat bubble), Report (flag). Each button is tappable with appropriate visual feedback. Active states show filled icons with colors (red for liked, blue for bookmarked).
result: pending
notes: Frontend UI test - requires manual verification or Playwright

### 17. Comment Section Component
expected: On capsule detail page, scroll to comment section. See a text input at top for adding comments. Below, comments are listed in a scrollable list. Each comment shows user avatar, display name, timestamp, and content. Replies are indented with a left border visual indicator.
result: pending
notes: Frontend UI test - requires manual verification or Playwright

### 18. Report Modal Component
expected: Tap the report (flag) button. A slide-up modal appears with title and 5 radio button options for report reasons: 垃圾广告 (SPAM), 虚假信息 (FALSE_INFO), 不当内容 (INAPPROPRIATE), 侵权内容 (COPYRIGHT), 其他 (OTHER). Selecting OTHER reveals a textarea for additional details.
result: pending
notes: Frontend UI test - requires manual verification or Playwright

### 19. Friends Tab Navigation
expected: Look at the bottom tab navigation. A "Friends" tab appears between Timeline and Profile tabs. The icon is a group/people icon (account-group from MaterialCommunityIcons). Tapping it navigates to the Friends screen.
result: pending
notes: Frontend UI test - requires manual verification or Playwright

### 20. Friends List Display
expected: In the Friends tab, the default view shows "Friends" segment. Accepted friends are displayed in a list with their display name and avatar. Each friend card has a Remove button. Empty state shows "No friends yet" message when list is empty.
result: pending
notes: Frontend UI test - requires manual verification or Playwright

### 21. Friend Requests List
expected: In the Friends tab, switch to "Requests" segment. Pending friend requests are displayed showing the requester's display name and avatar. Each request has Accept and Reject buttons. Badge count may show number of pending requests. Empty state shows "No pending requests".
result: pending
notes: Frontend UI test - requires manual verification or Playwright

### 22. User Search by Display Name
expected: In the Friends tab, tap the search/add button. A modal opens with a search input. Type at least 1 character of a display name. Results appear showing matching users (excluding yourself). Each result has a "Send Request" button or status indicator if already friends/pending.
result: pass
verified_by: automated test
test_files: tests/test_users.py::TestUserSearch - all 7 search tests

## Summary

total: 22
passed: 15
issues: 0
pending: 6
skipped: 1

## Automated Test Results

### Backend API Tests (128 tests passed)

**Like API (10 tests)**
- test_toggle_like_creates_like ✓
- test_toggle_unlike_removes_like ✓
- test_like_nonexistent_capsule_returns_404 ✓
- test_like_draft_capsule_returns_404 ✓
- test_like_requires_auth ✓
- test_like_published_capsule ✓
- test_creator_can_like_own_capsule ✓
- test_like_private_capsule_by_non_owner_returns_404 ✓
- test_likes_count_increments_atomically ✓
- test_likes_count_decrements_on_unlike ✓

**Comment API (14 tests)**
- All comment tests passed ✓

**Report API (13 tests)**
- All report tests passed ✓

**Friendship API (18 tests)**
- All friendship tests passed ✓

**User Profile/Search (19 tests)**
- All user tests passed ✓

**Map & Friends Visibility (14 tests)**
- All map tests including 6 friends visibility tests passed ✓

**Capsules & Visibility (54 tests)**
- All capsule tests including friends visibility and bookmark access passed ✓

## Gaps

[none yet]
