# Phase 2: Auth & Identity - Research

**Researched:** 2026-04-13
**Domain:** Authentication, Authorization, User Identity (FastAPI/Python backend)
**Confidence:** HIGH

## Summary

This phase implements user authentication and identity management for the Campus Time Capsule application. The core deliverables are: email/password and phone/SMS registration/login, JWT session management with HttpOnly cookies, role-based access control, and user profile management. The existing codebase provides a solid foundation with SQLAlchemy async models, Alembic migrations, and a layered architecture (api/models/schemas/services).

**Primary recommendation:** Use `python-jose[cryptography]` for JWT operations, `passlib[bcrypt]` for password hashing, and implement HttpOnly cookie-based JWT storage for frontend security. Mock SMS service for development, Alibaba Cloud SMS for production.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** 邮箱注册一步完成，发送验证邮件；手机注册需短信验证码确认 — 独立注册路径
- **D-02:** 手机验证码使用阿里云短信服务
- **D-03:** 密码强度：长度 >=8，必须包含数字和字母
- **D-04:** 短信服务商：开发阶段可使用 Mock 短信服务（固定验证码 123456），生产环境对接阿里云短信
- **D-05:** JWT 存储： HttpOnly Cookie（后端设置，前端无需手动管理，防 XSS）
- **D-06:** Token 过期： Access Token 1小时，Refresh Token 30天
- **D-07:** 刷新机制：轮换刷新（每次刷新返回新 AT 和新 RT，旧 token 立即失效）
- **D-08:** 登录限制：账户锁定（记录失败次数，5次失败后锁定账户15分钟）
- **D-09:** 登出机制：Token 黑名单（后端维护，登出时将 refresh token 加入黑名单）
- **D-10:** 多设备登录：允许多设备同时登录
- **D-11:** 密码重置：邮箱重置链接（包含 JWT，5分钟有效）
- **D-12:** 资料字段：扩展资料（display_name, bio, avatar_url）— 需数据库迁移添加 bio 字段
- **D-13:** 头像上传：延后至 Phase 4（使用 MinIO presigned URL 流程）
- **D-14:** 角色权限：简单角色检查（通过 role 字段区分，后端路由使用装饰器检查权限）
- **D-15:** 公开资料：包含统计（display_name, avatar_url, 胶囊创建数/解锁数/收藏数）
- **D-16:** API 文档：Swagger 自动文档（FastAPI 自动生成 `/docs`）
- **D-17:** 错误响应：统一格式 `{detail, code, field?}`，HTTPException 抛出

### Claude's Discretion
- 验证码有效期：5 分钟
- 用户统计：缓存字段（User 表添加 capsules_created、capsules_unlocked、capsules_collected 字段，定时任务或事件更新）
- API Schema 分离：UserSchema（公开）和 UserPrivateSchema（私有）

### Deferred Ideas (OUT OF SCOPE)
- **管理后台框架** — Phase 8 实现
- **社交功能（好友系统）** — Phase 7 实现
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| AUTH-01 | User can sign up with email and password | Standard Stack: python-jose + passlib + email-validator; Pattern: FastAPI OAuth2 flow |
| AUTH-02 | User can sign up with phone number and SMS verification code | Standard Stack: alibabacloud-dysmsapi (production) / Mock SMS (dev); Pattern: Verification code service |
| AUTH-03 | User can log in with email/password or phone/SMS code | Pattern: Dual authentication paths with unified JWT issuance |
| AUTH-04 | User session persists via JWT with refresh token rotation | Standard Stack: python-jose; Pattern: HttpOnly cookie + refresh token rotation |
| AUTH-05 | User can log out from any screen | Pattern: Token blacklist with in-memory or Redis storage |
| AUTH-06 | User can reset password via email link | Pattern: JWT-embedded password reset token with short expiry |
| AUTH-07 | System distinguishes regular users and admin roles | Existing: User.role enum (user/admin); Pattern: FastAPI Depends with role check |
| PROF-01 | User can view and edit display name and avatar | Existing: User model has display_name, avatar_url; bio field needed via migration |
| PROF-02 | User can view their own capsule statistics | New fields: capsules_created, capsules_unlocked, capsules_collected on User model |
| PROF-03 | User can view other users' public profiles | Pattern: Public schema with limited fields, private schema for own profile |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| python-jose[cryptography] | 3.4.0 | JWT generation and validation | FastAPI official docs recommend; JOSE standard support (JWT, JWS, JWE) [CITED: pypi.org/project/python-jose/] |
| passlib[bcrypt] | 1.7.4 | Password hashing with bcrypt | Industry standard; bcrypt handles salt internally; well-maintained [CITED: pypi.org/project/passlib/] |
| email-validator | 2.2.0 | Email format validation | Required by Pydantic EmailStr; validates deliverability [CITED: pypi.org/project/email-validator/] |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| alibabacloud-dysmsapi | latest | Alibaba Cloud SMS SDK | Production SMS verification codes |
| python-multipart | 0.0.9 | Form data parsing | Already installed; OAuth2 form-based login |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| python-jose | PyJWT | PyJWT is more actively maintained but requires separate library for crypto; python-jose bundles everything |
| passlib | bcrypt directly | passlib provides bcrypt + future algorithm flexibility + verification abstraction |
| in-memory blacklist | Redis | Redis scales better for distributed systems; in-memory simpler for single-instance dev |

**Installation:**
```bash
pip install "python-jose[cryptography]" "passlib[bcrypt]" email-validator alibabacloud-dysmsapi
```

**Version verification:** python-jose 3.4.0 (released 2022-08-12) is the latest stable. Project hasn't had updates but is mature and widely used. For new projects, PyJWT is also viable but python-jose remains the FastAPI tutorial standard.

## Architecture Patterns

### Recommended Project Structure
```
backend/app/
├── api/
│   ├── deps/              # NEW: Dependency injection
│   │   ├── __init__.py
│   │   └── auth.py        # get_current_user, require_role, etc.
│   └── v1/
│       ├── auth.py        # NEW: /register, /login, /logout, /refresh, /password-reset
│       ├── users.py       # NEW: /me, /me/stats, /{id} (public profile)
│       └── router.py      # Updated to include auth and users routers
├── models/
│   └── user.py            # Add: bio, capsules_created, capsules_unlocked, capsules_collected
├── schemas/
│   ├── __init__.py
│   ├── user.py            # NEW: UserCreate, UserLogin, UserResponse, UserPublic, TokenPayload
│   └── auth.py            # NEW: Token, TokenData, PasswordReset
├── services/
│   ├── __init__.py
│   ├── auth.py            # NEW: JWT generation, password hashing, verification
│   └── sms.py             # NEW: Mock SMS (dev) + Alibaba Cloud (prod)
└── config.py              # Add: JWT_SECRET_KEY, JWT_ALGORITHM, ACCESS_TOKEN_EXPIRE, REFRESH_TOKEN_EXPIRE
```

### Pattern 1: HttpOnly Cookie JWT Storage
**What:** Store JWT tokens in HttpOnly cookies set by the backend, preventing JavaScript access (XSS protection).
**When to use:** Always for web/mobile clients where XSS is a concern.
**Example:**
```python
# Source: FastAPI official docs + CONTEXT.md D-05
from fastapi import Response
from datetime import datetime, timedelta

def set_auth_cookies(response: Response, access_token: str, refresh_token: str):
    """Set JWT tokens as HttpOnly cookies."""
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=False,  # True in production (HTTPS)
        samesite="lax",
        max_age=3600,  # 1 hour (D-06)
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=30 * 24 * 3600,  # 30 days (D-06)
        path="/api/v1/auth/refresh",  # Only sent to refresh endpoint
    )

def clear_auth_cookies(response: Response):
    """Clear JWT cookies on logout."""
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
```

### Pattern 2: Refresh Token Rotation with Blacklist
**What:** Each refresh generates new access and refresh tokens; old refresh token is blacklisted.
**When to use:** Required by D-07 for security.
**Example:**
```python
# Source: CONTEXT.md D-07, D-09
from datetime import datetime
from typing import Optional

# In-memory blacklist for development; use Redis in production
_token_blacklist: set[str] = set()

def is_token_blacklisted(jti: str) -> bool:
    return jti in _token_blacklist

def blacklist_token(jti: str) -> None:
    _token_blacklist.add(jti)

async def refresh_tokens(refresh_token: str, db: AsyncSession) -> Optional[TokenPair]:
    """Rotate refresh token: issue new pair, blacklist old."""
    payload = decode_token(refresh_token)
    if not payload or is_token_blacklisted(payload.jti):
        return None

    # Blacklist old refresh token
    blacklist_token(payload.jti)

    # Issue new token pair
    user = await get_user_by_id(db, payload.sub)
    return create_token_pair(user)
```

### Pattern 3: Role-Based Access Control Dependency
**What:** FastAPI dependency that checks user role before allowing access.
**When to use:** Admin-only routes per D-14.
**Example:**
```python
# Source: CONTEXT.md D-14
from fastapi import Depends, HTTPException, status
from app.models.user import UserRole

async def get_current_user(
    db: AsyncSession = Depends(get_db),
    access_token: str = Cookie(None),
) -> User:
    """Extract and validate user from access token cookie."""
    if not access_token:
        raise HTTPException(status_code=401, detail="Not authenticated")

    payload = decode_token(access_token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    user = await db.get(User, payload.sub)
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")

    return user

def require_role(required_role: UserRole):
    """Factory for role-checking dependency."""
    async def role_checker(user: User = Depends(get_current_user)) -> User:
        if user.role != required_role and user.role != UserRole.admin:
            raise HTTPException(
                status_code=403,
                detail=f"Requires {required_role} role"
            )
        return user
    return role_checker

# Usage in route:
@router.get("/admin/users", dependencies=[Depends(require_role(UserRole.admin))])
async def list_all_users(...):
    ...
```

### Pattern 4: Account Lockout After Failed Attempts
**What:** Track failed login attempts, lock account after 5 failures for 15 minutes.
**When to use:** Required by D-08.
**Example:**
```python
# Source: CONTEXT.md D-08
from datetime import datetime, timedelta
from sqlalchemy import Column, Integer, DateTime

# Add to User model or create separate LoginAttempt model
class User(Base):
    # ... existing fields ...
    failed_login_attempts: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

async def check_account_locked(user: User) -> bool:
    if user.locked_until and user.locked_until > datetime.utcnow():
        return True
    return False

async def handle_failed_login(user: User, db: AsyncSession) -> None:
    user.failed_login_attempts += 1
    if user.failed_login_attempts >= 5:
        user.locked_until = datetime.utcnow() + timedelta(minutes=15)
    await db.commit()

async def handle_successful_login(user: User, db: AsyncSession) -> None:
    user.failed_login_attempts = 0
    user.locked_until = None
    await db.commit()
```

### Anti-Patterns to Avoid
- **Storing JWT in localStorage:** Vulnerable to XSS attacks. Use HttpOnly cookies (D-05).
- **Using same secret for access and refresh tokens:** Use separate secrets or include token type in payload.
- **Not rotating refresh tokens:** Allows stolen refresh tokens to be reused. Must rotate per D-07.
- **Checking role client-side only:** Always verify role server-side; client-side is for UI, not security.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Password hashing | Custom salt + hash | passlib[bcrypt] | Timing attacks, salt management, algorithm upgrades |
| JWT generation | Manual base64 + signing | python-jose | Proper JOSE format, standard claims, crypto handling |
| Email validation | Regex patterns | Pydantic EmailStr + email-validator | Deliverability checks, RFC compliance |
| SMS verification | Custom SMS gateway | alibabacloud-dysmsapi | Alibaba Cloud handles delivery, retries, compliance |
| Token blacklist | Custom database table | In-memory set (dev) / Redis (prod) | Simpler for single-instance; Redis for scale |

**Key insight:** Authentication is a high-risk security domain. Every component should use battle-tested libraries rather than custom implementations.

## Runtime State Inventory

> This phase is greenfield auth implementation, not a rename/refactor. No runtime state to audit.

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | None — new tables/columns will be created | N/A |
| Live service config | None — auth is new functionality | N/A |
| OS-registered state | None | N/A |
| Secrets/env vars | SECRET_KEY exists in config.py; JWT settings needed | Add JWT_SECRET_KEY, JWT_ALGORITHM, etc. to config |
| Build artifacts | None | N/A |

## Common Pitfalls

### Pitfall 1: Missing CORS Configuration for Cookies
**What goes wrong:** Frontend cannot receive/set cookies due to CORS policy.
**Why it happens:** Browsers require `credentials: 'include'` on fetch, and server must allow specific origin (not `*`).
**How to avoid:**
```python
# In main.py - already partially configured
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:8081"],  # Specific origins
    allow_credentials=True,  # Required for cookies
    allow_methods=["*"],
    allow_headers=["*"],
)
```
**Warning signs:** Login succeeds but cookies not set in browser DevTools.

### Pitfall 2: Token Expiry Not Validated
**What goes wrong:** Expired tokens accepted, or tokens never expire.
**Why it happens:** Forgetting to check `exp` claim during validation.
**How to avoid:** Always validate `exp` claim in decode function; catch `ExpiredSignatureError` from python-jose.
```python
from jose import jwt, JWTError, ExpiredSignatureError

def decode_token(token: str) -> Optional[TokenData]:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return TokenData(**payload)
    except ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except JWTError:
        return None
```

### Pitfall 3: SQL Injection in User Lookup
**What goes wrong:** User input directly interpolated into queries.
**Why it happens:** Not using SQLAlchemy parameterized queries.
**How to avoid:** Always use SQLAlchemy filter/find methods:
```python
# GOOD
user = await db.execute(select(User).where(User.email == email))

# BAD - never do this
await db.execute(text(f"SELECT * FROM users WHERE email = '{email}'"))
```

### Pitfall 4: Timing Attack on Password Verification
**What goes wrong:** Attacker can measure response time to guess valid emails.
**Why it happens:** Different code paths for "user not found" vs "wrong password".
**How to avoid:** Use constant-time password comparison and return same error message:
```python
# Always hash even if user not found (constant time)
dummy_hash = "$2b$12$dummyhashdummyhashdummyhashdum"
stored_hash = user.password_hash if user else dummy_hash
if not verify_password(password, stored_hash):
    raise HTTPException(status_code=401, detail="Invalid credentials")  # Same message
```

### Pitfall 5: Refresh Token in URL or Body
**What goes wrong:** Refresh token logged in server logs or browser history.
**Why it happens:** Sending refresh token via query params or request body.
**How to avoid:** Only send refresh token via HttpOnly cookie (path=/api/v1/auth/refresh).

## Code Examples

### User Schema Definitions
```python
# Source: CONTEXT.md D-17, Standard Pydantic patterns
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from app.models.user import UserRole

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    display_name: str | None = None

class UserPhoneCreate(BaseModel):
    phone: str = Field(..., pattern=r"^\+?1?\d{9,15}$")
    verification_code: str = Field(..., min_length=6, max_length=6)

class UserLogin(BaseModel):
    email: EmailStr | None = None
    phone: str | None = None
    password: str | None = None
    verification_code: str | None = None

class UserResponse(BaseModel):
    id: int
    email: str
    phone: str | None
    display_name: str | None
    avatar_url: str | None
    role: UserRole
    created_at: datetime

    class Config:
        from_attributes = True

class UserPublic(BaseModel):
    """Public profile visible to other users."""
    id: int
    display_name: str | None
    avatar_url: str | None
    capsules_created: int = 0
    capsules_unlocked: int = 0
    capsules_collected: int = 0

class TokenPayload(BaseModel):
    sub: int  # user_id
    exp: datetime
    iat: datetime
    jti: str  # unique token ID for blacklist
    type: str  # "access" or "refresh"
```

### JWT Service Implementation
```python
# Source: FastAPI official patterns + CONTEXT.md constraints
from jose import jwt
from datetime import datetime, timedelta
import uuid
from app.config import settings

def create_access_token(user_id: int) -> tuple[str, str]:
    """Create access token, return (token, jti)."""
    jti = str(uuid.uuid4())
    expire = datetime.utcnow() + timedelta(hours=1)  # D-06
    payload = {
        "sub": user_id,
        "exp": expire,
        "iat": datetime.utcnow(),
        "jti": jti,
        "type": "access",
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, jti

def create_refresh_token(user_id: int) -> tuple[str, str]:
    """Create refresh token, return (token, jti)."""
    jti = str(uuid.uuid4())
    expire = datetime.utcnow() + timedelta(days=30)  # D-06
    payload = {
        "sub": user_id,
        "exp": expire,
        "iat": datetime.utcnow(),
        "jti": jti,
        "type": "refresh",
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, jti

def create_token_pair(user_id: int) -> dict:
    """Create access + refresh token pair."""
    access_token, _ = create_access_token(user_id)
    refresh_token, _ = create_refresh_token(user_id)
    return {"access_token": access_token, "refresh_token": refresh_token}
```

### Password Service Implementation
```python
# Source: passlib documentation
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    """Hash password using bcrypt."""
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash."""
    return pwd_context.verify(plain_password, hashed_password)

def validate_password_strength(password: str) -> bool:
    """D-03: Length >=8, contains digit and letter."""
    if len(password) < 8:
        return False
    has_digit = any(c.isdigit() for c in password)
    has_letter = any(c.isalpha() for c in password)
    return has_digit and has_letter
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| JWT in localStorage | HttpOnly cookies | 2020+ | XSS protection |
| Single JWT | Access + Refresh pair | 2018+ | Short-lived access, long-lived sessions |
| Static refresh token | Refresh token rotation | 2020+ | Stolen token detection |
| Manual role checks | Dependency injection | FastAPI native | Cleaner code, testable |
| Session-based auth | Stateless JWT | 2015+ | Horizontal scaling |

**Deprecated/outdated:**
- **Session-based auth for mobile apps:** JWT is preferred for stateless mobile clients.
- **Basic Auth:** Always use Bearer tokens or cookie-based auth.

## Assumptions Log

> Claims tagged [ASSUMED] need user confirmation before becoming locked decisions.

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | React Native frontend can receive and store HttpOnly cookies from FastAPI backend | Architecture Patterns | Mobile apps may need different token storage strategy |
| A2 | Single server instance during development (in-memory blacklist acceptable) | Standard Stack | May need Redis earlier if running multiple containers |
| A3 | Alibaba Cloud SMS API is accessible from development environment with credentials | Standard Stack | May need VPN or different provider for development |

**Recommended validation:** Test React Native cookie handling with FastAPI before committing to HttpOnly cookie approach. If React Native cannot reliably handle cookies, fallback to Authorization header with secure storage.

## Open Questions

1. **React Native Cookie Handling**
   - What we know: HttpOnly cookies work well for web browsers; React Native's fetch/XMLHttpRequest handling varies.
   - What's unclear: Whether React Native's networking layer automatically sends cookies back to same origin.
   - Recommendation: Plan for dual support — HttpOnly cookies (primary) and Authorization header fallback. Test early in Wave 1.

2. **SMS Provider Credentials**
   - What we know: Alibaba Cloud SMS is the production provider (D-02).
   - What's unclear: Whether development environment has access to Alibaba Cloud SMS API.
   - Recommendation: Implement mock SMS service first (D-04); add real SMS integration as separate task after basic auth works.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | Backend runtime | ✓ | 3.12.12 | — |
| PostgreSQL | User data storage | ✓ | Docker 15-3.4-alpine | — |
| FastAPI | API framework | ✓ | >=0.115.0 | — |
| SQLAlchemy | ORM | ✓ | >=2.0.0 | — |
| pytest | Testing | ✓ | >=8.0.0 | — |
| pytest-asyncio | Async tests | ✓ | >=0.24.0 | — |
| httpx | Test client | ✓ | >=0.27.0 | — |
| python-jose | JWT | ✗ (needs install) | — | — |
| passlib | Password hashing | ✗ (needs install) | — | — |
| email-validator | Email validation | ✗ (needs install) | — | — |
| Alibaba Cloud SMS | Production SMS | ✗ (needs install + credentials) | — | Mock SMS |

**Missing dependencies with no fallback:**
- python-jose, passlib, email-validator — must install via pip

**Missing dependencies with fallback:**
- Alibaba Cloud SMS — use Mock SMS service for development (fixed code 123456)

## Validation Architecture

> nyquist_validation is enabled in config.json.

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 8.x + pytest-asyncio |
| Config file | pyproject.toml (testpaths=["tests"], asyncio_mode="auto") |
| Quick run command | `pytest tests/ -x -q` |
| Full suite command | `pytest tests/ -v --tb=short` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| AUTH-01 | User can register with email/password | unit + integration | `pytest tests/test_auth.py::test_register_email -x` | Wave 0 |
| AUTH-02 | User can register with phone/SMS | unit + integration | `pytest tests/test_auth.py::test_register_phone -x` | Wave 0 |
| AUTH-03 | User can login with email or phone | unit + integration | `pytest tests/test_auth.py::test_login -x` | Wave 0 |
| AUTH-04 | JWT session persists with refresh rotation | unit | `pytest tests/test_jwt.py -x` | Wave 0 |
| AUTH-05 | User can logout (token blacklisted) | unit | `pytest tests/test_auth.py::test_logout -x` | Wave 0 |
| AUTH-06 | User can reset password via email | unit + integration | `pytest tests/test_auth.py::test_password_reset -x` | Wave 0 |
| AUTH-07 | Role-based access control works | unit | `pytest tests/test_rbac.py -x` | Wave 0 |
| PROF-01 | User can view/edit profile | unit | `pytest tests/test_users.py::test_profile -x` | Wave 0 |
| PROF-02 | User can view own statistics | unit | `pytest tests/test_users.py::test_stats -x` | Wave 0 |
| PROF-03 | User can view public profiles | unit | `pytest tests/test_users.py::test_public_profile -x` | Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/ -x -q`
- **Per wave merge:** `pytest tests/ -v --tb=short`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/test_auth.py` — covers AUTH-01 to AUTH-06
- [ ] `tests/test_jwt.py` — JWT token creation, validation, expiry, blacklist
- [ ] `tests/test_rbac.py` — Role-based access control tests
- [ ] `tests/test_users.py` — Profile and statistics tests
- [ ] `tests/conftest.py` — Add auth fixtures: test_user, auth_client, mock_sms
- [ ] Framework install: `pip install python-jose[cryptography] passlib[bcrypt] email-validator`

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | yes | python-jose JWT + passlib bcrypt |
| V3 Session Management | yes | HttpOnly cookies + refresh token rotation |
| V4 Access Control | yes | Role-based FastAPI Depends |
| V5 Input Validation | yes | Pydantic schemas + email-validator |
| V6 Cryptography | yes | bcrypt for passwords, HS256 for JWT |

### Known Threat Patterns for FastAPI + JWT Auth

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| XSS token theft | Information Disclosure | HttpOnly cookies (D-05) |
| Credential stuffing | Spoofing | Rate limiting + account lockout (D-08) |
| JWT tampering | Tampering | HMAC signature verification |
| Session fixation | Spoofing | Issue new token on authentication |
| Brute force login | Denial of Service | Account lockout after 5 failures (D-08) |
| CSRF | Tampering | SameSite cookie attribute |

## Sources

### Primary (HIGH confidence)
- pypi.org/project/python-jose/ - Version 3.4.0, JOSE standard support
- pypi.org/project/passlib/ - Version 1.7.4, bcrypt integration
- pypi.org/project/email-validator/ - Pydantic EmailStr dependency
- FastAPI Security Tutorial (fastapi.tiangolo.com/tutorial/security/oauth2-jwt/) - Official patterns

### Secondary (MEDIUM confidence)
- CONTEXT.md - User decisions locked for this phase
- Existing codebase - Models, database, config structure verified via Read tool

### Tertiary (LOW confidence)
- [ASSUMED] React Native cookie handling — needs validation with actual RN app

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - All packages are mature, widely-used, and recommended by FastAPI docs
- Architecture: HIGH - Patterns follow FastAPI best practices and CONTEXT.md decisions
- Pitfalls: HIGH - Common authentication pitfalls well-documented in security literature

**Research date:** 2026-04-13
**Valid until:** 30 days - Authentication patterns are stable; library versions should be rechecked before implementation
