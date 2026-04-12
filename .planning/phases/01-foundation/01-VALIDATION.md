---
phase: 01
slug: foundation
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-12
---

# Phase 01 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.3 |
| **Config file** | pyproject.toml (tool.pytest) |
| **Quick run command** | `pytest tests/ -x -q` |
| **Full suite command** | `pytest tests/ -v --cov=app` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/ -x -q`
- **After every plan wave:** Run `pytest tests/ -v`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 01-01-01 | 01 | 1 | INFRA-01 | T-01-01 | .env not in version control | smoke | `test -f .gitignore && grep -q .env .gitignore` | ❌ W0 | ⬜ pending |
| 01-01-02 | 01 | 1 | INFRA-04 | — | N/A | smoke | `curl http://localhost:8000/docs` | ❌ W0 | ⬜ pending |
| 01-02-01 | 02 | 1 | INFRA-01 | — | N/A | smoke | `docker compose up -d && curl http://localhost:8000/health` | ❌ W0 | ⬜ pending |
| 01-03-01 | 03 | 2 | INFRA-02 | — | N/A | integration | `alembic upgrade head` | ❌ W0 | ⬜ pending |
| 01-03-02 | 03 | 2 | INFRA-03 | — | N/A | integration | `pytest tests/test_schema.py -v` | ❌ W0 | ⬜ pending |
| 01-04-01 | 04 | 2 | INFRA-04 | — | N/A | smoke | `curl http://localhost:8000/docs` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/conftest.py` — pytest fixtures (test database, test client)
- [ ] `tests/test_health.py` — basic health endpoint test
- [ ] `tests/test_schema.py` — verify all tables exist
- [ ] Framework config: `[tool.pytest]` in pyproject.toml
- [ ] Docker Compose smoke test setup

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Docker Compose 全服务启动 | INFRA-01 | 需要运行 Docker 守护进程 | `docker compose up -d` then verify all containers healthy |
| Swagger UI 可访问 | INFRA-04 | 需要浏览器交互 | Open http://localhost:8000/docs in browser |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15 seconds
