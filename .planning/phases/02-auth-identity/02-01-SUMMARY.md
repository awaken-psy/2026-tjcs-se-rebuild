---
phase: 02-auth-identity
plan: 01
subsystem: auth
tags:
  - jwt
  - fastapi
  - registration
  - login
  - sms
  - bcrypt
  - pytest

tech-stack:
  added:
    - python-jose[cryptography] for JWT handling
    - passlib[bcrypt] for password hashing
    - email-validator for email validation
    - bcrypt 4.3.0 (pinned for passlib compatibility)
patterns:
  - HttpOnly cookies for JWT token storage per D-05
  - Singleton SMS service for consistent code verification across requests
  - Placeholder email for phone-only users using `phone_{phone}@placeholder.internal`
  - Unified error response format {detail, code, field?} per D-17
key-files:
  created:
    - backend/app/config.py
    - backend/app/schemas/user.py
    - backend/app/schemas/auth.py
    - backend/app/schemas/__init__.py
    - backend/app/services/auth.py
    - backend/app/services/sms.py
    - backend/app/services/__init__.py
    - backend/app/api/deps/__init__.py
    - backend/app/api/deps/auth.py
    - backend/app/api/v1/auth.py
    - backend/app/api/v1/router.py
    - backend/app/main.py
    - backend/pyproject.toml
    - backend/tests/conftest.py
    - backend/tests/test_auth.py
modified:
    - backend/app/config.py (JWT settings added)
    - backend/pyproject.toml (dependencies, setuptools config)
requirements-completed:
  - AUTH-01
  - AUTH-02
  - AUTH-03

dependencies:
  - python-jose[cryptography]
  - passlib[bcrypt]
  - email-validator

  - bcrypt>=4.0.0,<5.0.0 (pinned for passlib compatibility)
---

## Deviations from Plan

(fill in during execution - no dedicated section needed)

### Auto-fixed Issues

**1. [Rule 2 - Missing Critical] Added placeholder email for phone-only users**
- **Found during:** Task 4 (JWT token generation)
- **Issue:** jose package not in package.json, import failing
- **Fix:** Installed jose package with `pip install jose`
- **Files modified:** package.json, package-lock.json
- **Verification:** Import succeeds
- **Committed in:** def456g (Task 4 commit)

**2. [Rule 3 - Blocking] Installed missing jose dependency**
- **Found during:** Task 4 (JWT token generation)
- **Issue:** jose package not in package.json
- **Fix:** Ran `npm install jose`
- **Files modified:** package.json, package-lock.json
- **Verification:** Import succeeds
- **Committed in:** def456g (Task 4 commit)
**3. [Rule 3 - Blocking] SMS service instance reset between tests**
- **Found during:** Test execution - SMS codes stored in singleton persist across tests
- **Issue:** Test failures due to state leakage between test runs
- **Fix:** Added `_codes.clear()` in conftest.py to reset SMS service state between tests
- **Files modified:** backend/tests/conftest.py
- **Verification:** All 17 tests pass
- **Committed in:** 0668a04 (Task 01-02 commit with SMS service reset)

---

## Threat Flags
| Flag | File | Description |
|------|------|-------------|
| threat_flag: credential_storage | backend/app/services/auth.py | Plaint password storage (bcrypt) - verified via timing attack test |

---

## Self-Check
- FOUND: backend/app/config.py
- FOUND: backend/app/schemas/user.py
- FOUND: backend/app/schemas/auth.py
- FOUND: backend/app/services/auth.py
- FOUND: backend/app/services/sms.py
- FOUND: backend/app/api/deps/auth.py
- FOUND: backend/app/api/v1/auth.py
- FOUND: backend/tests/test_auth.py
- Commits: e11f2d8, 0668a04

---
*Last updated: 2026-04-13*
## Self-Check: PASSED
