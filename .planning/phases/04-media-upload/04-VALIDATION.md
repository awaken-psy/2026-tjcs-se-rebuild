---
phase: 04
slug: media-upload
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-14
---

# Phase 04 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x + pytest-asyncio |
| **Config file** | `backend/pyproject.toml` [tool.pytest.ini_options] |
| **Quick run command** | `cd backend && python -m pytest tests/ -x -q --tb=short 2>&1 \| tail -5` |
| **Full suite command** | `cd backend && python -m pytest tests/ -v --tb=short` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && python -m pytest tests/ -x -q --tb=short 2>&1 | tail -5`
- **After every plan wave:** Run `cd backend && python -m pytest tests/ -v --tb=short`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 04-01-01 | 01 | 1 | CAPS-02 | T-01 | Object key uses UUID, no user-supplied path | unit | `cd backend && python -m pytest tests/test_media.py -x -q` | ❌ W0 | ⬜ pending |
| 04-01-02 | 01 | 1 | CAPS-02 | T-02 | Presigned URL expires in 10 minutes | unit | `cd backend && python -m pytest tests/test_media.py -x -q` | ❌ W0 | ⬜ pending |
| 04-02-01 | 02 | 1 | CAPS-02 | T-03 | File size <= 5MB, type in whitelist | unit | `cd backend && python -m pytest tests/test_media.py -x -q` | ❌ W0 | ⬜ pending |
| 04-02-02 | 02 | 1 | CAPS-02 | — | MediaRef created only after verification | unit | `cd backend && python -m pytest tests/test_media.py -x -q` | ❌ W0 | ⬜ pending |
| 04-03-01 | 03 | 1 | PROF-01 | — | Avatar upload updates User.avatar_url | unit | `cd backend && python -m pytest tests/test_media.py -x -q` | ❌ W0 | ⬜ pending |
| 04-04-01 | 04 | 2 | CAPS-02 | — | MinIO objects deleted with capsule | integration | `cd backend && python -m pytest tests/test_media.py -x -q` | ❌ W0 | ⬜ pending |
| 04-04-02 | 04 | 2 | CAPS-02 | T-04 | Rate limit: 20/min returns 429 | unit | `cd backend && python -m pytest tests/test_media.py -x -q` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `backend/tests/test_media.py` — stubs for presign, confirm, delete, avatar, rate-limit tests
- [ ] `backend/tests/conftest.py` — MinIO mock fixtures (if not present)
- [ ] MinIO mock helper — mock `minio.Minio` client for unit tests

*If none: "Existing infrastructure covers all phase requirements."*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Presigned URL actually works with curl | CAPS-02 | Needs real MinIO running | `curl -X PUT -T test.jpg "{presigned_url}"` then verify in MinIO console |
| Image displays in gallery | CAPS-02 | Frontend behavior | Visual check in browser |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
