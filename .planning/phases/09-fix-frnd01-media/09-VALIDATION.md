---
phase: 9
slug: fix-frnd01-media
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-16
---

# Phase 9 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x |
| **Config file** | backend/pyproject.toml (pytest.ini_options) |
| **Quick run command** | `pytest backend/tests/test_media.py -x` |
| **Full suite command** | `pytest backend/tests/` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest backend/tests/test_media.py -x`
- **After every plan wave:** Run `pytest backend/tests/`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 60 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 09-01-01 | 01 | 1 | FRND-01 | T-01 | Friendship status check (accepted only) | integration | `pytest backend/tests/test_media.py::test_get_media_url_friends_only_as_friend -x` | ⚠️ W0 | ⬜ pending |
| 09-01-02 | 01 | 1 | FRND-01 | T-02 | Non-friend 403 on friends-only media | integration | `pytest backend/tests/test_media.py::test_get_media_url_friends_only_as_non_friend_returns_403 -x` | ⚠️ W0 | ⬜ pending |
| 09-01-03 | 01 | 1 | FRND-01 | T-03 | Pending friendship denied access | integration | `pytest backend/tests/test_media.py::test_get_media_url_pending_friendship_returns_403 -x` | ⚠️ W0 | ⬜ pending |
| 09-01-04 | 01 | 1 | FRND-01 | T-04 | Friend can list media | integration | `pytest backend/tests/test_media.py::test_list_media_friends_only_as_friend -x` | ⚠️ W0 | ⬜ pending |
| 09-01-05 | 01 | 1 | FRND-01 | T-05 | Non-friend 403 on list | integration | `pytest backend/tests/test_media.py::test_list_media_friends_only_as_non_friend_returns_403 -x` | ⚠️ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `backend/tests/test_media.py` — add 5 new tests for friends-only media access
- [ ] `backend/tests/conftest.py` — add `friends_only_capsule_with_media` fixture
- [ ] `backend/tests/conftest.py` — add `MockObjectStat` fixture (or ensure it's available)

*If none: "Existing infrastructure covers all phase requirements."*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Verify presigned URL is only generated AFTER access control passes | FRND-01 | Requires MinIO inspection | 1. Create friends-only capsule with media 2. As non-friend, try to get media URL 3. Verify MinIO logs show no presigned URL generated 4. As friend, get media URL 5. Verify MinIO logs show presigned URL generated |

*If none: "All phase behaviors have automated verification."*

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
