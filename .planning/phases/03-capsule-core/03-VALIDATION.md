---
phase: 03
slug: capsule-core
status: draft
nyquist_compliant: true
wave_0_complete: true
created: 2026-04-13
---

# Phase 3 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x with pytest-asyncio |
| **Config file** | backend/pyproject.toml |
| **Quick run command** | `pytest backend/tests/test_capsules.py -x` |
| **Full suite command** | `pytest backend/tests/ -v` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest backend/tests/test_capsules.py -x`
- **After every plan wave:** Run `pytest backend/tests/ -v`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 03-01-01 | 01 | 0 | CAPS-01 to MNG-03 | — | Test stubs | unit | `pytest tests/test_capsules.py -x` | W0 | pending |
| 03-01-02 | 01 | 0 | D-24 | — | deleted_at Mapped annotation | unit | `python -c "from app.models.capsule import Capsule; ..."` | W0 | pending |
| 03-01-03 | 01 | 0 | D-12, D-13 | — | @model_validator cross-field | unit | `python -c "from app.schemas.capsule import CapsuleCreate; ..."` | W0 | pending |
| 03-02-01 | 02 | 1 | CAPS-06 | T-03-06 | Ownership enforced | unit | `pytest tests/test_capsules.py::test_create_capsule -x` | W0 | pending |
| 03-02-02 | 02 | 1 | MNG-01 | T-03-10 | Status check on PATCH | unit | `pytest tests/test_capsules.py::test_update_unlocked_capsule_returns_403 -x` | W0 | pending |
| 03-02-03 | 02 | 1 | MNG-02 | T-03-07 | Ownership on DELETE | unit | `pytest tests/test_capsules.py::test_soft_delete -x` | W0 | pending |
| 03-03-01 | 03 | 2 | MNG-03 | T-03-12 | Stats ownership check | unit | `pytest tests/test_stats.py::test_stats_for_owned_capsule -x` | W0 | pending |
| 03-03-02 | 03 | 2 | D-20, D-22 | T-03-13 | Debounce on view count | unit | `pytest tests/test_stats.py::test_view_count_debounce -x` | W0 | pending |
| 03-03-03 | 03 | 2 | D-21 | — | Immediate likes/unlocks | unit | `pytest tests/test_stats.py::test_like_increments_immediately -x` | W0 | pending |

*Status: pending / green / red / flaky*

---

## Wave Structure

| Wave | Plans | Tasks | Focus |
|------|-------|-------|-------|
| 0 | 03-01 | 3 | Test stubs, model annotations, schema validators |
| 1 | 03-02 | 3 | Capsule CRUD API endpoints |
| 2 | 03-03 | 3 | Statistics and view tracking |

---

## Wave 0 Requirements

- [x] `backend/tests/test_capsules.py` — stubs for CAPS-01, CAPS-02, CAPS-03, CAPS-04, CAPS-05, CAPS-06, CAPS-07, MNG-01, MNG-02, MNG-03
- [x] `backend/tests/conftest.py` — add capsule fixtures (capsule_client, cleanup_capsules)
- [x] Existing test infrastructure from Phase 2 (conftest.py with client, auth_client, admin_client)
- [x] Model has `deleted_at: Mapped[datetime | None]` annotation (per D-24)
- [x] Schema has `@model_validator` for unlock_type/unlock_at cross-field validation (per D-12, D-13)

*Existing infrastructure covers: FastAPI test client, auth fixtures. New fixtures needed for capsule operations.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| None | — | — | — |

*All phase behaviors have automated verification.*

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 30s
- [x] `nyquist_compliant: true` set in frontmatter
- [x] `wave_0_complete: true` set in frontmatter

**Approval:** pending