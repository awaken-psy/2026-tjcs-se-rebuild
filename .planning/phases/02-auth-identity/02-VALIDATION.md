---
phase: 02
slug: auth-identity
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-13
---

# Phase 2 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x + pytest-asyncio |
| **Config file** | pyproject.toml (testpaths=["tests"], asyncio_mode="auto") |
| **Quick run command** | `pytest tests/ -x -q` |
| **Full suite command** | `pytest tests/ -v --tb=short` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/ -x -q`
- **After every plan wave:** Run `pytest tests/ -v --tb=short`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 02-01-01 | 01 | 1 | AUTH-01 | T-02-01 | Password hashed with bcrypt before storage | unit | `pytest tests/test_auth.py::test_register_email -x` | ❌ W0 | ⬜ pending |
| 02-01-02 | 01 | 1 | AUTH-02 | T-02-02 | SMS code validated before account creation | unit | `pytest tests/test_auth.py::test_register_phone -x` | ❌ W0 | ⬜ pending |
| 02-02-01 | 02 | 1 | AUTH-03 | T-02-03 | Credentials validated with timing-safe comparison | unit | `pytest tests/test_auth.py::test_login -x` | ❌ W0 | ⬜ pending |
| 02-02-02 | 02 | 1 | AUTH-04 | T-02-04 | JWT tokens signed with HS256, expiry validated | unit | `pytest tests/test_jwt.py -x` | ❌ W0 | ⬜ pending |
| 02-03-01 | 03 | 2 | AUTH-05 | T-02-05 | Refresh token blacklisted on logout | unit | `pytest tests/test_auth.py::test_logout -x` | ❌ W0 | ⬜ pending |
| 02-03-02 | 03 | 2 | AUTH-06 | T-02-06 | Password reset token expires in 5 minutes | unit | `pytest tests/test_auth.py::test_password_reset -x` | ❌ W0 | ⬜ pending |
| 02-04-01 | 04 | 2 | AUTH-07 | T-02-07 | Role checked on protected routes | unit | `pytest tests/test_rbac.py -x` | ❌ W0 | ⬜ pending |
| 02-05-01 | 05 | 3 | PROF-01 | N/A | Profile update validated with Pydantic | unit | `pytest tests/test_users.py::test_profile -x` | ❌ W0 | ⬜ pending |
| 02-05-02 | 05 | 3 | PROF-02 | N/A | Statistics returned from cached fields | unit | `pytest tests/test_users.py::test_stats -x` | ❌ W0 | ⬜ pending |
| 02-05-03 | 05 | 3 | PROF-03 | N/A | Public profile excludes sensitive fields | unit | `pytest tests/test_users.py::test_public_profile -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_auth.py` — covers AUTH-01 to AUTH-06 (register, login, logout, password reset)
- [ ] `tests/test_jwt.py` — JWT token creation, validation, expiry, blacklist
- [ ] `tests/test_rbac.py` — Role-based access control tests
- [ ] `tests/test_users.py` — Profile and statistics tests
- [ ] `tests/conftest.py` — Add auth fixtures: test_user, auth_client, mock_sms
- [ ] Framework install: `pip install python-jose[cryptography] passlib[bcrypt] email-validator`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Email verification link delivery | AUTH-01 | Requires external SMTP server | Send test email, verify receipt |
| SMS verification code delivery (production) | AUTH-02 | Requires Alibaba Cloud SMS credentials | Send test SMS to real phone number |
| HttpOnly cookie behavior in React Native | AUTH-04 | Requires running mobile app | Login via RN app, verify cookie storage |

*All core behaviors have automated verification; manual tests are for external service integration only.*

---

## Threat Reference Table

| Threat ID | STRIDE | Standard Mitigation | Test Coverage |
|-----------|--------|---------------------|---------------|
| T-02-01 | Information Disclosure | bcrypt password hashing | test_auth.py::test_register_email |
| T-02-02 | Spoofing | SMS code validation | test_auth.py::test_register_phone |
| T-02-03 | Spoofing | Timing-safe credential comparison | test_auth.py::test_login |
| T-02-04 | Tampering | JWT signature verification + expiry | test_jwt.py |
| T-02-05 | Spoofing | Token blacklist on logout | test_auth.py::test_logout |
| T-02-06 | Tampering | Short-lived reset token (5 min) | test_auth.py::test_password_reset |
| T-02-07 | Elevation of Privilege | Role-based access control | test_rbac.py |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
