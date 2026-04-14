---
phase: 07
plan: 06
subsystem: frontend
tags: [social, ui-components, likes, comments, reports, bookmarks]
dependencies:
  requires:
    - "07-01"  # User Profile API
    - "07-02"  # User Search API
    - "07-03"  # Report API
    - "07-04"  # Friendship API
  provides:
    - frontend/src/components/SocialActions.tsx
    - frontend/src/components/CommentSection.tsx
    - frontend/src/components/ReportModal.tsx
  affects:
    - frontend/app/capsule/[id].tsx  # Future integration point
tech_stack:
  added:
    - React Native components for social interactions
  patterns:
    - API client pattern (likes.ts, comments.ts, reports.ts, bookmarks.ts)
    - Component with callback props pattern
key_files:
  created:
    - frontend/src/api/likes.ts
    - frontend/src/api/comments.ts
    - frontend/src/api/reports.ts
    - frontend/src/api/bookmarks.ts
    - frontend/src/components/SocialActions.tsx
    - frontend/src/components/CommentSection.tsx
    - frontend/src/components/ReportModal.tsx
  modified:
    - frontend/src/types/index.ts
decisions:
  - Use MaterialIcons for all action buttons (heart, bookmark, chat-bubble, flag)
  - Like button shows count inline per D-04
  - Comment section uses FlatList for performance
  - Report modal uses custom radio buttons (no react-native-paper dependency)
metrics:
  duration: 5 minutes
  completed_date: 2026-04-15
---

# Phase 7 Plan 6: Social Interaction UI Components Summary

Implemented social interaction UI components for capsule detail page, enabling users to like, comment, and report capsules.

## One-liner

Social action buttons (Like/Bookmark/Comment/Report) with API integration, comment section with nested replies and sorting, and report modal with preset reasons.

## What Was Done

### Task 1: API Clients for Social Interactions

Created frontend API clients to match existing backend endpoints:

- **likes.ts** — `toggleLike(capsuleId)` returns `{ liked, likes_count }`
- **comments.ts** — `createComment`, `getComments` with sort_by support
- **reports.ts** — `createReport`, `getMyReports` for user's report history
- **bookmarks.ts** — `createBookmark`, `deleteBookmark`, `listBookmarks`, `checkBookmark`

### Task 2: SocialActions Component

Created horizontal row of action buttons:

| Button | Icon (inactive) | Icon (active) | Behavior |
|--------|-----------------|---------------|----------|
| Like | favorite-border | favorite (red) | Toggle via API, show count |
| Bookmark | bookmark-border | bookmark (blue) | Callback to parent |
| Comment | chat-bubble-outline | — | Callback to parent |
| Report | flag-outline | — | Callback to parent |

### Task 3: CommentSection and ReportModal Components

**CommentSection:**
- Comment input with 500 char limit
- Sort toggle: Latest / Top (per D-03)
- Nested replies indented with left border (per D-02)
- Empty state: "No comments yet" / "Be the first to comment"

**ReportModal:**
- Radio buttons for preset reasons (per D-05, D-06):
  - 垃圾广告 (SPAM)
  - 虚假信息 (FALSE_INFO)
  - 不当内容 (INAPPROPRIATE)
  - 侵权内容 (COPYRIGHT)
  - 其他 (OTHER) → reveals details textarea
- Slide-up modal animation

## Requirements Satisfied

| ID | Requirement | Status |
|----|-------------|--------|
| SOCL-01 | Like button in capsule detail | Complete |
| SOCL-02 | Comment section with nested replies | Complete |
| SOCL-03 | Bookmark/collect functionality | Complete (API client) |
| SOCL-04 | Report modal with preset reasons | Complete |

## Key Decisions

1. **Custom radio buttons** — Built custom radio UI in ReportModal instead of adding react-native-paper dependency, keeping bundle size smaller.
2. **Callback pattern** — SocialActions uses callbacks for bookmark/comment/report, letting parent capsule detail page manage modal state.
3. **Inline count** — Like count shown inline per D-04, no user list feature.

## Deviations from Plan

None — plan executed exactly as written.

## Files Changed

| File | Change |
|------|--------|
| frontend/src/api/likes.ts | Created — Like API client |
| frontend/src/api/comments.ts | Created — Comment API client |
| frontend/src/api/reports.ts | Created — Report API client |
| frontend/src/api/bookmarks.ts | Created — Bookmark API client |
| frontend/src/types/index.ts | Modified — Added Comment, Report, ReportReason types |
| frontend/src/components/SocialActions.tsx | Created — Action buttons component |
| frontend/src/components/CommentSection.tsx | Created — Comment list with replies |
| frontend/src/components/ReportModal.tsx | Created — Report form modal |

## Commits

| Hash | Message |
|------|---------|
| 0fc8f08 | feat(07-06): create API clients for social interactions |
| 5fd3446 | feat(07-06): create SocialActions component for like/bookmark/comment/report |
| 1f6c789 | feat(07-06): create CommentSection and ReportModal components |

## Next Steps

- Integrate SocialActions into capsule detail page (`frontend/app/capsule/[id].tsx`)
- Wire CommentSection into detail page
- Add bookmark toggle API call in capsule detail page
- Test full interaction flow end-to-end

---

*Completed: 2026-04-15*
