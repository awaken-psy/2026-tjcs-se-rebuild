# Phase 8: Admin Dashboard - Research

**Researched:** 2026-04-15
**Domain:** Admin dashboard for content moderation, user management, and system statistics
**Confidence:** HIGH

## Summary

Phase 8 implements the admin dashboard functionality integrated into the existing React Native mobile app. Key decisions from CONTEXT.md lock the approach: admin features are embedded in the mobile app (not a separate web app), public capsules publish without pre-approval (only reports trigger moderation), and banned users are blocked at login (403 Forbidden).

The research reveals a straightforward implementation path:
1. **Backend**: Create `AdminLog` model for audit trail, admin API endpoints with `require_role(UserRole.admin)` protection, and statistics queries using existing SQLAlchemy patterns
2. **Frontend**: Add admin entry in profile tab, create admin pages (reports, users, stats, logs) using React Native Paper components and Zustand state management
3. **Security**: All admin endpoints protected by role check; actions logged for accountability

**Primary recommendation:** Follow the existing API patterns (reports.py, users.py) for admin endpoints. Use the established `require_role(UserRole.admin)` dependency for authorization. Statistics queries should use `func.count()` patterns already in the codebase.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** 管理后台集成到现有移动端 App，不单独搭建 Web 应用
- **D-02:** 管理入口位于「我的」页面内，管理员可见「管理入口」按钮
- **D-03:** 点击管理入口进入管理页面，包含举报审核、用户管理、统计数据三个子页面
- **D-04:** 复用现有 React Native Paper 组件库和 Zustand 状态管理
- **D-05:** 公开胶囊发布时无需审核，直接进入 published 状态
- **D-06:** 仅用户举报后进入审核流程，管理员处理举报时做决策
- **D-07:** 审核界面为举报列表视图，按举报时间倒序排列待处理举报
- **D-08:** 管理员可驳回举报（无操作，举报状态变为 reviewed）
- **D-09:** 管理员可确认举报，选择以下一个或多个动作：删除胶囊（软删除 is_deleted=true）、警告创建者（发送系统通知）、封禁创建者（is_active=false）
- **D-10:** 举报处理后，通知举报者处理结果（推送 + 应用内通知）
- **D-11:** 被封禁用户（is_active=false）无法登录，API 返回 403 Forbidden
- **D-12:** 封禁为永久性，需管理员手动解封
- **D-13:** 解封后用户恢复正常登录和使用
- **D-14:** 管理员可通过用户 ID、邮箱、手机号精确搜索用户
- **D-15:** 用户列表显示：ID、昵称、邮箱、注册时间、状态（正常/封禁）
- **D-16:** 管理员可封禁/解封用户
- **D-17:** 记录所有管理操作：审核举报、封禁用户、解封用户
- **D-18:** 日志字段：id、admin_id、action_type、target_type、target_id、created_at
- **D-19:** action_type 枚举：report_dismiss、report_confirm_capsule_delete、report_confirm_user_warn、report_confirm_user_ban、user_ban、user_unban
- **D-20:** 管理员可查看操作日志列表，按时间倒序分页
- **D-21:** 展示四个核心指标卡片：总用户数、总胶囊数、今日活跃用户、今日解锁事件
- **D-22:** 数据实时查询数据库计算（不做预计算缓存）
- **D-23:** 今日活跃用户定义：当日有登录行为的用户数

### Claude's Discretion
- 管理页面的具体 UI 布局和样式
- 举报列表每页显示条数（默认 20）
- 操作日志保留期限

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ADMN-01 | Admin can view and approve/reject pending public capsules | Per D-05/D-06: No pre-approval needed. Reports trigger moderation. Admin dismisses or confirms reports (D-08/D-09). |
| ADMN-02 | Admin can view and process user reports (dismiss or take action) | Admin API processes reports with actions: dismiss, delete capsule, warn user, ban user (D-08/D-09/D-10). |
| ADMN-03 | Admin can view user list and ban/unban users | User search by ID/email/phone (D-14), list with status (D-15), ban/unban endpoints (D-16). |
| ADMN-04 | Admin can view system statistics dashboard | Four metrics: total users, total capsules, DAU, daily unlocks (D-21/D-22/D-23). |
| ADMN-05 | Admin can view moderation action log | AdminLog model (D-17/D-18/D-19/D-20), paginated list endpoint. |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| FastAPI | 0.115.0+ | Admin API endpoints | Existing framework, auto docs, `require_role()` ready |
| SQLAlchemy 2.0 | 2.0.0+ | AdminLog model, statistics queries | Existing ORM, async support |
| React Native Paper | 5.15.1 | Admin UI components | Existing UI library, Dialog, Card, List components |
| Zustand | 5.0.12 | Admin state management | Existing state pattern, see authStore.ts |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest | 8.0.0+ | Admin endpoint tests | All admin API tests |
| httpx | 0.27.0+ | Async test client | Existing test pattern |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Separate admin web app | Next.js admin portal | Per D-01: locked to mobile app integration |
| Pre-approval moderation | Publish-then-review | Per D-05: locked to no pre-approval |
| Cached statistics | Materialized views | Per D-22: locked to real-time queries |

**Installation:** No new dependencies required. All components exist in the project.

## Architecture Patterns

### Recommended Project Structure

```
backend/
├── app/
│   ├── models/
│   │   └── admin_log.py          # NEW: AdminLog model
│   ├── api/v1/
│   │   ├── admin.py              # NEW: Admin endpoints
│   │   └── router.py             # MODIFY: include admin router
│   ├── schemas/
│   │   └── admin.py              # NEW: Admin request/response schemas
│   └── services/
│       └── admin.py              # NEW: Admin business logic

frontend/
├── app/
│   ├── (tabs)/
│   │   └── profile.tsx           # MODIFY: Add admin entry button
│   └── (admin)/                  # NEW: Admin route group
│       ├── _layout.tsx
│       ├── index.tsx             # Admin dashboard home
│       ├── reports.tsx           # Report moderation
│       ├── users.tsx             # User management
│       └── logs.tsx              # Action log
├── src/
│   ├── api/
│   │   └── admin.ts              # NEW: Admin API client
│   └── stores/
│       └── adminStore.ts         # NEW: Admin state
```

### Pattern 1: Admin Endpoint Protection
**What:** All admin endpoints use `require_role(UserRole.admin)` dependency
**When to use:** Every admin-only endpoint
**Example:**
```python
# Source: backend/app/api/deps/auth.py (existing)
from app.api.deps.auth import require_role
from app.models.user import UserRole

@router.get("/admin/reports/pending")
async def list_pending_reports(
    admin: User = Depends(require_role(UserRole.admin)),
    db: AsyncSession = Depends(get_db),
):
    """List pending reports for moderation."""
    # Only admins reach this point
    ...
```

### Pattern 2: AdminLog Model Design
**What:** Audit trail for all admin actions per D-17/D-18/D-19
**When to use:** Every admin action logs before returning
**Example:**
```python
# Source: per CONTEXT.md D-17~D-20
import enum
from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

class AdminActionType(str, enum.Enum):
    report_dismiss = "report_dismiss"
    report_confirm_capsule_delete = "report_confirm_capsule_delete"
    report_confirm_user_warn = "report_confirm_user_warn"
    report_confirm_user_ban = "report_confirm_user_ban"
    user_ban = "user_ban"
    user_unban = "user_unban"

class AdminLog(Base):
    __tablename__ = "admin_logs"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    admin_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"))
    action_type: Mapped[AdminActionType] = mapped_column(Enum(AdminActionType))
    target_type: Mapped[str] = mapped_column(String(50))  # "report", "user", "capsule"
    target_id: Mapped[int] = mapped_column(Integer)
    created_at = mapped_column(DateTime, server_default=func.now())
```

### Pattern 3: Statistics Query Pattern
**What:** Real-time database queries for dashboard metrics
**When to use:** D-21/D-22/D-23 stats endpoint
**Example:**
```python
# Source: backend/app/services/stats.py pattern (existing)
from sqlalchemy import func, select
from datetime import datetime, timezone

async def get_system_stats(db: AsyncSession) -> dict:
    """Get dashboard statistics per D-21/D-22."""
    today = datetime.now(timezone.utc).date()
    
    # Total users
    total_users = (await db.execute(select(func.count(User.id)))).scalar()
    
    # Total capsules (non-deleted)
    total_capsules = (await db.execute(
        select(func.count(Capsule.id)).where(Capsule.is_deleted == False)
    )).scalar()
    
    # Daily active users (logged in today) - D-23
    # Note: Requires tracking last_login_at or using session table
    # Simplified: count users with updated_at today for MVP
    dau = (await db.execute(
        select(func.count(User.id)).where(
            func.date(User.updated_at) == today
        )
    )).scalar()
    
    # Daily unlock events
    daily_unlocks = (await db.execute(
        select(func.count(Capsule.id)).where(
            Capsule.status == CapsuleStatus.unlocked,
            func.date(Capsule.updated_at) == today
        )
    )).scalar()
    
    return {
        "total_users": total_users,
        "total_capsules": total_capsules,
        "daily_active_users": dau,
        "daily_unlock_events": daily_unlocks,
    }
```

### Pattern 4: Frontend Admin Store
**What:** Zustand store for admin state management
**When to use:** Admin pages state (reports list, users list, stats)
**Example:**
```typescript
// Source: frontend/src/stores/authStore.ts pattern (existing)
import { create } from 'zustand';

interface AdminState {
  pendingReports: Report[];
  users: User[];
  stats: SystemStats | null;
  isLoading: boolean;
  fetchPendingReports: () => Promise<void>;
  processReport: (reportId: number, action: ProcessAction) => Promise<void>;
  // ... other admin actions
}

export const useAdminStore = create<AdminState>((set, get) => ({
  pendingReports: [],
  users: [],
  stats: null,
  isLoading: false,
  fetchPendingReports: async () => {
    set({ isLoading: true });
    const reports = await adminApi.getPendingReports();
    set({ pendingReports: reports, isLoading: false });
  },
  // ...
}));
```

### Anti-Patterns to Avoid

- **Unprotected admin endpoints:** Every admin endpoint MUST use `require_role(UserRole.admin)` - no exceptions
- **Pre-approval moderation flow:** Per D-05, capsules publish directly; only reports trigger moderation
- **Physical delete for capsules:** Always use soft delete (`is_deleted=True`) per D-09
- **Caching statistics:** Per D-22, always query database in real-time
- **Missing audit log:** Every admin action MUST create an AdminLog record per D-17

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Role-based access control | Custom decorator | `require_role(UserRole.admin)` | Already exists in auth.py |
| API client | Fetch wrapper | Existing api/client.ts with axios | Handles auth, 401 redirect |
| UI components | Custom dialogs | React Native Paper Dialog | Consistent UX, existing dependency |
| State management | React useState | Zustand store | Established pattern, see authStore |
| Pagination | Custom logic | page/page_size pattern from reports.py | Consistent API |

**Key insight:** The codebase has established patterns for auth, API, UI, and state. Admin features should follow these exactly - no new patterns needed.

## Common Pitfalls

### Pitfall 1: Missing Role Check on Admin Endpoints
**What goes wrong:** Non-admin users can access admin endpoints
**Why it happens:** Forgetting to add `Depends(require_role(UserRole.admin))`
**How to avoid:** Every admin endpoint must have the role dependency. Write tests with non-admin client.
**Warning signs:** 200 response from admin endpoint with regular user token

### Pitfall 2: Not Logging Admin Actions
**What goes wrong:** No audit trail for accountability
**Why it happens:** Focusing on the action itself and forgetting to create AdminLog
**How to avoid:** Create AdminLog record in the same transaction as the action, before commit
**Warning signs:** AdminLog table empty after admin operations

### Pitfall 3: Incorrect DAU Definition
**What goes wrong:** Counting all users instead of daily active users
**Why it happens:** D-23 specifies "users with login behavior today" but no login tracking exists
**How to avoid:** For MVP, use `updated_at` as proxy, or add `last_login_at` field to User model
**Warning signs:** DAU equals total_users

### Pitfall 4: Banned User Can Still Login
**What goes wrong:** Banned users receive 200 instead of 403
**Why it happens:** Login endpoint doesn't check `is_active` before issuing token
**How to avoid:** Verify login endpoint checks `user.is_active` and returns 403 if False per D-11
**Warning signs:** Banned user can authenticate successfully

### Pitfall 5: Not Notifying Report Submitter
**What goes wrong:** User who reported never knows the outcome
**Why it happens:** Forgetting D-10 requirement
**How to avoid:** After processing report, call PushService to notify reporter
**Warning signs:** No push notification sent after report resolution

## Code Examples

Verified patterns from existing codebase:

### Report Processing with Actions
```python
# Source: Pattern from backend/app/api/v1/reports.py
@router.post("/admin/reports/{report_id}/process")
async def process_report(
    report_id: int,
    body: ProcessReportRequest,
    admin: User = Depends(require_role(UserRole.admin)),
    db: AsyncSession = Depends(get_db),
):
    """Process a report per D-08, D-09, D-10."""
    report = await db.get(Report, report_id)
    if not report:
        raise HTTPException(404, detail="Report not found")
    
    # D-08: Dismiss - just update status
    if body.action == "dismiss":
        report.status = ReportStatus.reviewed
    # D-09: Confirm with actions
    elif body.action == "confirm":
        report.status = ReportStatus.resolved
        if body.delete_capsule:
            capsule = await db.get(Capsule, report.capsule_id)
            capsule.is_deleted = True
        if body.ban_user:
            capsule = await db.get(Capsule, report.capsule_id)
            user = await db.get(User, capsule.creator_id)
            user.is_active = False
        # ... warn user via notification
    
    # D-17: Log the action
    log = AdminLog(
        admin_id=admin.id,
        action_type=body.action,  # Map to enum
        target_type="report",
        target_id=report_id,
    )
    db.add(log)
    await db.commit()
    
    # D-10: Notify reporter
    push_service = get_push_service()
    await push_service.send_notification(
        db, [report.reporter_id],
        "举报处理完成",
        f"您的举报已处理：{body.action}",
    )
    
    return {"status": "ok"}
```

### User Search and Ban/Unban
```python
# Source: Pattern from backend/app/api/v1/users.py admin_list_users
@router.get("/admin/users")
async def admin_search_users(
    query: str | None = Query(None),  # ID, email, or phone
    admin: User = Depends(require_role(UserRole.admin)),
    db: AsyncSession = Depends(get_db),
):
    """Search users per D-14, D-15."""
    stmt = select(User)
    if query:
        # Try parsing as ID
        try:
            user_id = int(query)
            stmt = stmt.where(User.id == user_id)
        except ValueError:
            # Search email or phone
            stmt = stmt.where(
                (User.email == query) | (User.phone == query)
            )
    
    result = await db.execute(stmt)
    users = result.scalars().all()
    
    return {
        "items": [
            {
                "id": u.id,
                "display_name": u.display_name,
                "email": u.email,
                "created_at": u.created_at,
                "is_active": u.is_active,  # D-15: status
            }
            for u in users
        ]
    }

@router.post("/admin/users/{user_id}/ban")
async def ban_user(
    user_id: int,
    admin: User = Depends(require_role(UserRole.admin)),
    db: AsyncSession = Depends(get_db),
):
    """Ban user per D-16, D-11, D-12."""
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(404, detail="User not found")
    
    user.is_active = False
    
    # Log action
    log = AdminLog(
        admin_id=admin.id,
        action_type=AdminActionType.user_ban,
        target_type="user",
        target_id=user_id,
    )
    db.add(log)
    await db.commit()
    
    return {"status": "banned"}
```

### Frontend Admin Entry in Profile
```tsx
// Source: frontend/app/(tabs)/profile.tsx (modify existing)
import { useAuth } from '../../src/hooks/useAuth';
import { useRouter } from 'expo-router';
import { Button } from 'react-native-paper';

export default function ProfileScreen() {
  const { user } = useAuth();
  const router = useRouter();

  return (
    <View style={styles.container}>
      {/* ... existing content ... */}
      
      {/* D-02: Admin entry visible only to admins */}
      {user?.role === 'admin' && (
        <Button
          mode="contained"
          icon="shield"
          onPress={() => router.push('/(admin)/index')}
        >
          管理入口
        </Button>
      )}
    </View>
  );
}
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Separate admin web portal | Mobile app integration | D-01 decision | Simplifies deployment, single codebase |
| Pre-approval moderation | Report-then-moderate | D-05/D-06 decision | Reduces friction for creators |
| Manual role checks | `require_role()` dependency | Phase 2 | Consistent, declarative authorization |

**Deprecated/outdated:**
- Direct role comparison (`if user.role == "admin"`): Use `require_role()` dependency instead

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | DAU can use `updated_at` field as proxy for login activity | Statistics Pattern | May overcount; could add `last_login_at` field |
| A2 | Login endpoint already checks `is_active` and returns 403 | Pitfall 4 | Need to verify in auth.py |

**Verification needed:**
- Check if login endpoint (`/auth/login`) checks `user.is_active` and returns 403 for banned users

## Open Questions

1. **DAU Measurement Precision**
   - What we know: D-23 defines DAU as "users with login behavior today"
   - What's unclear: No `last_login_at` field exists on User model
   - Recommendation: For MVP, use `updated_at` as proxy. For accuracy, add `last_login_at` field and update on each login.

2. **Notification System for Warnings**
   - What we know: D-09 mentions "warn creator" action
   - What's unclear: No in-app notification system exists (only push)
   - Recommendation: Use PushService to send warning notification. In-app notification system is out of scope.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| PostgreSQL | AdminLog table, stats queries | ✓ | 15+ (via Docker) | — |
| FastAPI | Admin endpoints | ✓ | 0.115.0+ | — |
| React Native Paper | Admin UI | ✓ | 5.15.1 | — |
| Zustand | Admin state | ✓ | 5.0.12 | — |
| pytest | Admin tests | ✓ | 8.0.0+ | — |

**Missing dependencies with no fallback:** None

**Missing dependencies with fallback:** None

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 8.0.0+ with pytest-asyncio |
| Config file | pyproject.toml [tool.pytest.ini_options] |
| Quick run command | `pytest tests/test_admin.py -x` |
| Full suite command | `pytest -x` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ADMN-01 | Admin views/processes reports | unit | `pytest tests/test_admin.py::test_process_report -x` | ❌ Wave 0 |
| ADMN-02 | Admin processes user reports | unit | `pytest tests/test_admin.py::test_dismiss_report -x` | ❌ Wave 0 |
| ADMN-03 | Admin bans/unbans users | unit | `pytest tests/test_admin.py::test_ban_user -x` | ❌ Wave 0 |
| ADMN-04 | Admin views statistics | unit | `pytest tests/test_admin.py::test_get_stats -x` | ❌ Wave 0 |
| ADMN-05 | Admin views action log | unit | `pytest tests/test_admin.py::test_list_admin_logs -x` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/test_admin.py -x`
- **Per wave merge:** `pytest -x`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `backend/tests/test_admin.py` — covers all ADMN requirements
- [ ] AdminLog model in `backend/app/models/admin_log.py`
- [ ] Admin API in `backend/app/api/v1/admin.py`
- [ ] Admin schemas in `backend/app/schemas/admin.py`
- [ ] Frontend admin store in `frontend/src/stores/adminStore.ts`
- [ ] Frontend admin API in `frontend/src/api/admin.ts`

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | yes | JWT + require_role() for admin access |
| V3 Session Management | yes | Existing JWT rotation in SecureStore |
| V4 Access Control | yes | require_role(UserRole.admin) on all admin endpoints |
| V5 Input Validation | yes | Pydantic schemas for all admin requests |
| V6 Cryptography | no | No cryptographic operations in admin module |

### Known Threat Patterns for Admin Dashboard

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Privilege escalation | Elevation | require_role() on every endpoint |
| Audit log tampering | Tampering | Immutable log table, admin_id foreign key |
| Mass assignment | Tampering | Pydantic schemas whitelist fields |
| IDOR (Insecure Direct Object Reference) | Information Disclosure | Verify admin role before any action |

### Security Checklist for Implementation
- [ ] Every admin endpoint has `Depends(require_role(UserRole.admin))`
- [ ] AdminLog records created in same transaction as action
- [ ] No admin actions return sensitive data (passwords, tokens)
- [ ] Ban/unban operations validate target user exists
- [ ] Report processing validates report exists and is pending

## Sources

### Primary (HIGH confidence)
- `.planning/phases/08-admin-dashboard/08-CONTEXT.md` - All D-xx decisions
- `backend/app/api/deps/auth.py` - require_role() implementation
- `backend/app/models/user.py` - User model with role, is_active
- `backend/app/models/report.py` - Report model with status enum
- `backend/tests/conftest.py` - admin_client fixture pattern

### Secondary (MEDIUM confidence)
- `backend/app/api/v1/reports.py` - Report API pattern
- `backend/app/api/v1/users.py` - User API with admin_list_users
- `frontend/src/stores/authStore.ts` - Zustand store pattern
- `frontend/src/api/client.ts` - API client with auth interceptor

### Tertiary (LOW confidence)
- WebSearch for FastAPI admin patterns — not needed, existing patterns sufficient
- WebSearch for React Native admin UI — not needed, existing components sufficient

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - All components exist in codebase
- Architecture: HIGH - Patterns established in existing code
- Pitfalls: HIGH - Based on existing codebase analysis
- Security: HIGH - require_role() already implemented and tested

**Research date:** 2026-04-15
**Valid until:** 30 days (stable patterns)
