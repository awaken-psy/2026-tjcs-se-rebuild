---
phase: 07
slug: social-friends
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-15
---

# Phase 7 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 7.x |
| **Config file** | backend/pytest.ini (project root) |
| **Quick run command** | `pytest backend/tests/test_{module}.py -x` |
| **Full suite command** | `pytest backend/tests/` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest backend/tests/test_{module}.py -x`
- **After every plan wave:** Run `pytest backend/tests/`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 07-01-01 | 01 | 1 | SOCL-01 | T-07-01 | Toggle like on public capsule only | unit | `pytest backend/tests/test_likes.py -x` | ❌ W0 | ⬜ pending |
| 07-01-02 | 01 | 1 | SOCL-01 | T-07-02 | Like count atomic update | unit | `pytest backend/tests/test_likes.py::test_like_count -x` | ❌ W0 | ⬜ pending |
| 07-02-01 | 02 | 1 | SOCL-02 | T-07-03 | Comment on accessible capsule | unit | `pytest backend/tests/test_comments.py -x` | ❌ W0 | ⬜ pending |
| 07-02-02 | 02 | 1 | SOCL-02 | T-07-04 | Nested replies via parent_id | unit | `pytest backend/tests/test_comments.py::test_nested_replies -x` | ❌ W0 | ⬜ pending |
| 07-03-01 | 03 | 1 | SOCL-04 | T-07-05 | Report with preset reason | unit | `pytest backend/tests/test_reports.py -x` | ❌ W0 | ⬜ pending |
| 07-03-02 | 03 | 1 | SOCL-04 | T-07-06 | Allow multiple reports (D-08) | unit | `pytest backend/tests/test_reports.py::test_multiple_reports -x` | ❌ W0 | ⬜ pending |
| 07-04-01 | 04 | 2 | SOCL-05 | T-07-07 | Block self-friending | unit | `pytest backend/tests/test_friendships.py::test_self_friend_blocked -x` | ❌ W0 | ⬜ pending |
| 07-04-02 | 04 | 2 | SOCL-06 | — | Accept request by accepter only | unit | `pytest backend/tests/test_friendships.py::test_accept_request -x` | ❌ W0 | ⬜ pending |
| 07-04-03 | 04 | 2 | SOCL-07 | — | List friends with accepted status | unit | `pytest backend/tests/test_friendships.py::test_list_friends -x` | ❌ W0 | ⬜ pending |
| 07-04-04 | 04 | 2 | SOCL-08 | — | Delete friend silently | unit | `pytest backend/tests/test_friendships.py::test_remove_friend -x` | ❌ W0 | ⬜ pending |
| 07-05-01 | 05 | 2 | FRND-01 | T-07-08 | Friends-only visible to friends | integration | `pytest backend/tests/test_map.py::test_friends_visibility -x` | ❌ W0 | ⬜ pending |
| 07-05-02 | 05 | 2 | FRND-02 | — | Semi-transparent pin for friends | integration | `pytest backend/tests/test_map.py -x` | ⚠️ extend | ⬜ pending |
| 07-05-03 | 05 | 3 | FRND-03 | — | Visibility update allowed | unit | `pytest backend/tests/test_capsules.py::test_update_visibility -x` | ⚠️ extend | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `backend/tests/test_likes.py` — stubs for SOCL-01
- [ ] `backend/tests/test_comments.py` — stubs for SOCL-02
- [ ] `backend/tests/test_reports.py` — stubs for SOCL-04
- [ ] `backend/tests/test_friendships.py` — stubs for SOCL-05~08
- [ ] `backend/app/schemas/like.py` — Like schemas
- [ ] `backend/app/schemas/comment.py` — Comment schemas
- [ ] `backend/app/schemas/report.py` — Report schemas
- [ ] `backend/app/schemas/friendship.py` — Friendship schemas
- [ ] `frontend/src/api/likes.ts` — Like API client
- [ ] `frontend/src/api/comments.ts` — Comment API client
- [ ] `frontend/src/api/reports.ts` — Report API client
- [ ] `frontend/src/api/friends.ts` — Friendship API client
- [ ] `frontend/app/(tabs)/friends.tsx` — Friends Tab

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Semi-transparent friends pin | FRND-02 | Visual rendering verification | Create friends-only capsule, verify opacity 0.6 on map |
| Friend request badge count | D-14 | Real-time badge update | Send friend request, verify badge appears on Friends tab |
| Comment nested reply expansion | D-02 | UI interaction flow | Create nested comments, verify tap-to-expand works |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
