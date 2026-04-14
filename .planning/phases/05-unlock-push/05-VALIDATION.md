---
phase: 5
slug: unlock-push
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-14
---

# Phase 5 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 7.x + pytest-asyncio |
| **Config file** | backend/pyproject.toml |
| **Quick run command** | `cd backend && python -m pytest tests/ -x -q --tb=short` |
| **Full suite command** | `cd backend && python -m pytest tests/ -v --tb=long` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && python -m pytest tests/ -x -q --tb=short`
- **After every plan wave:** Run `cd backend && python -m pytest tests/ -v --tb=long`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 05-01-01 | 01 | 1 | UNLK-01 | — | N/A | unit | `pytest tests/test_unlock.py::test_time_unlock_check -v` | ❌ W0 | ⬜ pending |
| 05-01-02 | 01 | 1 | UNLK-01 | — | N/A | unit | `pytest tests/test_unlock.py::test_time_unlock_batch -v` | ❌ W0 | ⬜ pending |
| 05-02-01 | 02 | 1 | UNLK-02, PUSH-02 | — | N/A | integration | `pytest tests/test_checkin.py::test_checkin_nearby -v` | ❌ W0 | ⬜ pending |
| 05-02-02 | 02 | 1 | UNLK-02 | — | N/A | unit | `pytest tests/test_checkin.py::test_checkin_rate_limit -v` | ❌ W0 | ⬜ pending |
| 05-03-01 | 03 | 1 | PUSH-01, PUSH-03 | — | N/A | unit | `pytest tests/test_push.py::test_mock_push -v` | ❌ W0 | ⬜ pending |
| 05-03-02 | 03 | 1 | PUSH-03 | — | N/A | unit | `pytest tests/test_push.py::test_jpush_service -v` | ❌ W0 | ⬜ pending |
| 05-04-01 | 04 | 2 | UNLK-04, PUSH-01, PUSH-02 | — | N/A | integration | `pytest tests/test_unlock.py::test_unlock_triggers_push -v` | ❌ W0 | ⬜ pending |
| 05-04-02 | 04 | 2 | UNLK-05, PUSH-04 | — | N/A | integration | `pytest tests/test_unlock.py::test_nearby_unlockable -v` | ❌ W0 | ⬜ pending |
| 05-05-01 | 05 | 2 | UNLK-04 | — | N/A | unit | `pytest tests/test_bookmark.py::test_add_bookmark -v` | ❌ W0 | ⬜ pending |
| 05-05-02 | 05 | 2 | UNLK-04 | — | N/A | unit | `pytest tests/test_bookmark.py::test_remove_bookmark -v` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `backend/tests/test_unlock.py` — stubs for UNLK-01, UNLK-05
- [ ] `backend/tests/test_checkin.py` — stubs for UNLK-02
- [ ] `backend/tests/test_push.py` — stubs for PUSH-01, PUSH-03
- [ ] `backend/tests/test_bookmark.py` — stubs for UNLK-04 (bookmark + push to bookmarkers)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| 推送通知到达设备 | PUSH-01, PUSH-02 | 需要真实设备 token 和 JPush 配置 | 1. 配置真实 JPush 凭证 2. 创建胶囊并等待解锁 3. 检查设备通知 |
| 前台主动拉取解锁列表 | PUSH-04 | 需要前端应用运行 | 1. 打开 App 2. 触发胶囊解锁 3. 验证前台显示解锁列表 |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
