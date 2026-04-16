---
status: awaiting_human_verify
trigger: "capsule-bottom-sheet-missing-interactions"
created: 2026-04-15T00:00:00Z
updated: 2026-04-15T00:00:00Z
---

## Current Focus
hypothesis: CONFIRMED - CapsuleBottomSheet missing interaction features
test: verify build passes and interaction data flows correctly
expecting: backend returns interaction data, frontend displays interaction buttons
next_action: request human verification

## Symptoms
expected: 半页栏应该显示完整交互功能（点赞数、收藏按钮、评论数量等）
actual: 只显示胶囊名称和描述，没有交互功能
errors: 没有错误信息
reproduction: 1. 打开地图页面 2. 查看胶囊 pin 图标 3. 点击 pin 图标 4. 半页栏出现，但没有点赞、收藏、评论等功能
started: 从未实现过，这是一个功能缺失问题

## Eliminated

## Evidence
- timestamp: 2026-04-15T00:00:00Z
  checked: CapsuleBottomSheet.tsx component
  found: Component only displays title, tags, status, unlock_type, date, distance - no interaction UI
  implication: Missing integration with existing SocialActions component

- timestamp: 2026-04-15T00:00:00Z
  checked: SocialActions.tsx component
  found: Fully implemented component with like, bookmark, comment, report buttons
  implication: Component exists but is not used in CapsuleBottomSheet

- timestamp: 2026-04-15T00:00:00Z
  checked: backend MapCapsuleSummary schema
  found: Only returns id, title, tags, status, unlock_type, visibility, created_at, distance_meters
  implication: Backend missing interaction data (likes_count, comments_count, is_liked, is_bookmarked)

- timestamp: 2026-04-15T00:00:00Z
  checked: Like, Bookmark, Comment models
  found: All models exist with proper relationships to Capsule
  implication: Data is stored but not queried in get_capsule_summary service

- timestamp: 2026-04-15T00:00:00Z
  checked: Backend tests after fix
  found: All 14 tests pass
  implication: Backend changes are valid

- timestamp: 2026-04-15T00:00:00Z
  checked: Expo build after fix
  found: Build succeeds with web bundle
  implication: Frontend changes compile correctly

## Resolution
root_cause: Two-part issue: 1) Backend MapCapsuleSummary schema and service don't return interaction data (likes_count, comments_count, is_liked, is_bookmarked), 2) Frontend CapsuleBottomSheet doesn't use the existing SocialActions component
fix: Added interaction data fields to MapCapsuleSummary schema, updated get_capsule_summary service to query Like/Bookmark/Comment counts and user status, added interaction buttons (like, bookmark, comment) to CapsuleBottomSheet with proper API calls
verification: Backend tests pass (14/14), Expo build succeeds
files_changed:
  - backend/app/schemas/map.py
  - backend/app/services/map.py
  - frontend/src/api/map.ts
  - frontend/src/components/CapsuleBottomSheet.tsx
