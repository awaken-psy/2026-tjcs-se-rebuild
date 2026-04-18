---
status: resolved
trigger: "my-capsule-page-empty"
created: 2026-04-18T00:00:00Z
updated: 2026-04-18T00:00:00Z
resolved: 2026-04-18T00:00:00Z
---

## Current Focus
hypothesis: The My Capsule page (profile.tsx) is not implemented - it only shows a title and admin button, with no capsule listing or data fetching logic
test: Compare profile.tsx with timeline.tsx to see the difference
expecting: profile.tsx has no capsule fetching/display logic while timeline.tsx does
next_action: Issue has been resolved with full backend API extension and frontend implementation

## Symptoms
expected: 在 My Capsule 页面显示用户创建的胶囊，包含筛选选项（unlock_type, visibility, status, 是否已解锁）和搜索框（可搜索 tags/标题/内容）
actual: 页面完全空白，没有发送任何 API 请求，没有显示任何内容
errors: 浏览器控制台没有错误信息
reproduction: 进入 My Capsule 页面
timeline: Timeline 视图能正常显示胶囊卡片，说明数据获取功能本身是正常的

## Eliminated

## Evidence
- timestamp: 2026-04-18T00:00:00Z
  checked: frontend/app/(tabs)/profile.tsx
  found: Profile page only displays user name and admin button, no capsule listing
  implication: The My Capsule functionality is not implemented in profile.tsx
- timestamp: 2026-04-18T00:00:00Z
  checked: frontend/app/(tabs)/timeline.tsx
  found: Timeline page correctly fetches capsules using listMyCapsules API and displays them
  implication: Data fetching works, just not in profile.tsx
- timestamp: 2026-04-18T00:00:00Z
  checked: backend/app/api/v1/capsules.py
  found: Backend only supports filtering by status and sorting by sort_by, not by unlock_type, visibility, or search
  implication: Some expected filters (unlock_type, visibility, search) are not supported by backend yet

## Resolution
root_cause: The profile.tsx page (My Capsules tab) was not implemented - it only showed a title and admin button without any capsule listing, filtering, or search functionality. Additionally, the backend API lacked support for unlock_type, visibility, and search filtering.

fix: Extended backend API and implemented complete frontend functionality:

### Backend Changes (backend/app/api/v1/capsules.py, backend/app/services/capsule.py):
1. Added query parameters to GET /api/v1/capsules:
   - `status`: Filter by CapsuleStatus (draft, pending, published, unlocked)
   - `visibility`: Filter by Visibility (private, friends, public)
   - `unlock_type`: Filter by UnlockType (time, location, none)
   - `search`: Search in title, content, and tags (case-insensitive)
   - `sort_by`: Sort by created_at or unlock_at

2. Updated get_capsules_by_user service to support all new filters with database-level filtering for optimal performance

### Frontend Changes (frontend/src/api/capsules.ts, frontend/app/(tabs)/profile.tsx):
1. Updated listMyCapsules API function to support all new query parameters
2. Added type exports: CapsuleStatus, CapsuleVisibility, UnlockType
3. Implemented complete My Capsules page with:
   - Collapsible filter panel (Show/Hide Filters button)
   - Search box for title, content, and tags
   - Status filter (All, Draft, Pending, Published, Unlocked)
   - Visibility filter (All, Private, Friends, Public)
   - Unlock Type filter (All, Time, Location, None)
   - Sort options (Created, Unlock)
   - Clear All Filters button
   - Proper loading and empty states
   - Server-side filtering for all filters (improved performance)
4. Removed duplicate header to avoid conflict with tab bar title

Note: "is unlocked" filter can be achieved using the status filter with value 'unlocked'.

verification: User confirmed the changes are correct
files_changed: [
  "backend/app/api/v1/capsules.py",
  "backend/app/services/capsule.py",
  "frontend/src/api/capsules.ts",
  "frontend/app/(tabs)/profile.tsx"
]

## Summary
The issue was resolved by:
1. Extending the backend API to support comprehensive filtering and search
2. Implementing a complete My Capsules page in the frontend
3. Moving all filtering to server-side for better performance
4. Adding a collapsible filter panel for better UX
5. Supporting all requested filter types: status, visibility, unlock_type, and search
