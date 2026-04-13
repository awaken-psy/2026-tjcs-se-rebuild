---
phase: 03-capsule-core
reviewed: 2026-04-14T00:00:00Z
depth: standard
files_reviewed: 14
files_reviewed_list:
  - backend/alembic/versions/a1b2c3d4e5f6_add_capsule_views_table.py
  - backend/app/api/v1/capsules.py
  - backend/app/api/v1/router.py
  - backend/app/models/__init__.py
  - backend/app/models/capsule.py
  - backend/app/models/capsule_view.py
  - backend/app/schemas/capsule.py
  - backend/app/schemas/stats.py
  - backend/app/services/__init__.py
  - backend/app/services/capsule.py
  - backend/app/services/stats.py
  - backend/tests/conftest.py
  - backend/tests/test_capsules.py
  - backend/tests/test_stats.py
findings:
  critical: 2
  warning: 4
  info: 5
  total: 11
status: issues_found
---

# Phase 03: Code Review Report

**Reviewed:** 2026-04-14T00:00:00Z
**Depth:** standard
**Files Reviewed:** 14
**Status:** issues_found

## Summary

对 Phase 03 的全部 14 个源文件进行了标准深度审查。代码整体架构良好，Pydantic 验证完备，SQLAlchemy 异步 ORM 使用正确。数据库级分页已实现，迁移文件结构合理。

发现了 2 个严重问题（SRID 注释与实际不符、ValueError 可能导致 500 错误）、4 个警告（竞态条件、类型注解不一致、无 await 的异步函数）和 5 个信息级问题（未使用导入、函数内导入等）。

## Critical Issues

### CR-01: SRID 注释错误 -- 注释声称 GCJ-02 但实际使用 WGS-84

**File:** `backend/app/models/capsule.py:36-37`
**Issue:** `location` 列的注释写的是 `# GCJ-02 coordinate system (Chinese map standard)`，但代码中实际指定的 SRID 是 `4326`，这是 WGS-84（GPS 标准坐标系）。GCJ-02 在中国标准中对应的 SRID 是 `4490`。这意味着如果后续代码基于注释去处理坐标（例如进行 GCJ-02/WGS-84 偏移校正），会得到错误的结果。数据库中存储的坐标会被当作 GCJ-02 处理，但实际上是 WGS-84，导致地理位置计算偏差约 500 米。

**Fix:**
```python
# 如果实际需要 GCJ-02，修改 SRID 为 4490：
location = mapped_column(Geometry("POINT", srid=4490), nullable=False)

# 如果实际使用 WGS-04，修正注释：
# WGS-84 coordinate system (GPS standard)
location = mapped_column(Geometry("POINT", srid=4326), nullable=False)
```

### CR-02: `publish_capsule` 中的 ValueError 未被 API 层捕获

**File:** `backend/app/services/capsule.py:159-160`
**Issue:** `publish_capsule` 函数在胶囊状态不是 draft 时抛出 `ValueError`。在 `backend/app/api/v1/capsules.py:191-229` 的 `publish_capsule_endpoint` 中，虽然在调用 `publish_capsule` 之前手动检查了 `capsule.status != CapsuleStatus.draft` 并返回 400，但如果 `verify_ownership` 成功后 `publish_capsule` 仍然可能因为并发状态变更而抛出 `ValueError`，这个未捕获的异常会导致 500 Internal Server Error。同时，服务层抛出 `ValueError` 而非自定义异常违反了分层架构原则。

**Fix:**
```python
# 方案 A（推荐）：让 API 层已有的 status 检查作为唯一防线，
# 将 publish_capsule 中的 ValueError 改为断言或静默处理
# 因为 API 层已检查 status == draft，服务层应信任调用者

# 方案 B：在服务层定义专用异常并在 API 层捕获
class CapsuleStateError(Exception):
    pass

# services/capsule.py
async def publish_capsule(db, capsule):
    if capsule.status != CapsuleStatus.draft:
        raise CapsuleStateError(f"Cannot publish capsule with status '{capsule.status.value}'")
    ...

# api/v1/capsules.py
try:
    published = await publish_capsule(db, capsule)
except CapsuleStateError:
    raise HTTPException(status_code=400, ...)
```

## Warnings

### WR-01: `record_view` 存在竞态条件，防抖检查与写入非原子操作

**File:** `backend/app/services/stats.py:22-81`
**Issue:** `record_view` 函数执行防抖检查和更新分两步：先 `SELECT` 查询最近记录，再 `INSERT` 或 `UPDATE`，最后 commit。两个并发请求可能同时通过防抖检查（都在防抖窗口外），然后都执行增量操作，导致 `views_count` 被多计一次。此外，第二次查询（第 50-56 行）检查是否存在记录也是非原子的。这违反了"防抖保证不重复计数"的需求（D-22）。

**Fix:**
```python
# 使用数据库级别的 UPSERT + 原子检查，减少竞态窗口：
# 1. 使用 INSERT ... ON CONFLICT (PostgreSQL) 或类似语法
# 2. 将防抖检查与计数更新合并为单一原子操作
# 3. 使用 SELECT FOR UPDATE 锁定行
from sqlalchemy import text

async def record_view(db, user_id, capsule_id):
    now = datetime.now(timezone.utc)
    cutoff = now - DEBOUNCE_WINDOW

    # Try upsert with a single statement, then check if it was a new insert
    # For PostgreSQL:
    stmt = text("""
        INSERT INTO capsule_views (user_id, capsule_id, viewed_at)
        VALUES (:uid, :cid, :now)
        ON CONFLICT (user_id, capsule_id)
        DO UPDATE SET viewed_at = :now
        RETURNING (xmax = 0) AS inserted
    """)
    result = await db.execute(stmt, {"uid": user_id, "cid": capsule_id, "now": now})
    is_new = result.scalar()

    # Only increment if the viewed_at was actually updated from before the cutoff
    if is_new:
        await db.execute(
            update(Capsule).where(Capsule.id == capsule_id)
            .values(views_count=Capsule.views_count + 1)
        )
        await db.commit()
        return True

    # Check if previous view was before cutoff
    check = await db.execute(
        select(CapsuleView.viewed_at).where(
            CapsuleView.user_id == user_id,
            CapsuleView.capsule_id == capsule_id,
        )
    )
    prev = check.scalar_one_or_none()
    if prev and prev < cutoff:
        await db.execute(
            update(Capsule).where(Capsule.id == capsule_id)
            .values(views_count=Capsule.views_count + 1)
        )
        await db.commit()
        return True

    await db.commit()
    return False
```

### WR-02: `decrement_likes` 存在 TOCTOU 竞态条件

**File:** `backend/app/services/stats.py:97-115`
**Issue:** 先 SELECT 当前值再 UPDATE，两次操作之间无锁保护。如果两个请求同时读取到 `current=1`，都会执行递减，导致计数变为 -1，即使有 `current <= 0` 的守卫也无法完全避免。虽然在 API 层目前没有取消点赞的端点，但该函数已在 `services/__init__.py` 中导出供后续使用（Phase 7 SOCL-01），应提前修复。

**Fix:**
```python
async def decrement_likes(db: AsyncSession, capsule_id: int) -> None:
    """Decrement likes_count atomically. Guard against negative values."""
    result = await db.execute(
        update(Capsule)
        .where(Capsule.id == capsule_id)
        .where(Capsule.likes_count > 0)  # Atomic guard in WHERE clause
        .values(likes_count=Capsule.likes_count - 1)
    )
    await db.commit()
```

### WR-03: `location` 列缺少 Mapped 类型注解

**File:** `backend/app/models/capsule.py:37`
**Issue:** 模型中其他所有列都使用了 `Mapped[type]` 类型注解（如 `title: Mapped[str]`），但 `location` 列使用的是裸的 `mapped_column()` 调用，没有 Mapped 类型注解。这导致类型检查器无法推断 `location` 的类型，也使代码风格不一致。

**Fix:**
```python
# 使用 geoalchemy2 的 Geometry 类型标注
from geoalchemy2 import Geometry
location: Mapped[Geometry] = mapped_column(
    Geometry("POINT", srid=4326), nullable=False
)
```

### WR-04: `verify_ownership` 和 `verify_editable` 定义为 async 但没有 await

**File:** `backend/app/services/capsule.py:93-104`
**Issue:** 这两个函数声明为 `async def` 但函数体内没有任何 `await` 表达式。它们是纯同步的比较操作。虽然调用方使用 `await` 调用不会出错（会返回一个立即完成的协程），但这种不必要的 async 包装增加了调用开销，且向阅读者暗示这些函数有异步操作。在 Python 中，每个 `async def` 调用都会创建一个新的协程对象，对于频繁调用的权限检查函数，这是一种无谓的开销。

**Fix:**
```python
# 方案 A：移除 async（推荐，因为这些是纯同步操作）
def verify_ownership(capsule: Capsule, user_id: int) -> bool:
    """Verify that the user owns the capsule."""
    return capsule.creator_id == user_id

def verify_editable(capsule: Capsule) -> bool:
    """Verify that the capsule can be edited."""
    return capsule.status != CapsuleStatus.unlocked

# 调用方也需相应调整（去掉 await）
```

## Info

### IN-01: `capsule.py` 模型中 `tags` 字段的存储方式在不同数据库间不一致

**File:** `backend/app/models/capsule.py:82-84`
**Issue:** `tags` 字段定义为 `Mapped[list[str] | None] = mapped_column(String, nullable=True)`，注释说 "PostgreSQL ARRAY stored as JSON string in SQLite dev"。但实际列类型是 `String`，在 PostgreSQL 中也只是 VARCHAR，不是 ARRAY 类型。如果后续切换到 PostgreSQL 并期望使用原生 ARRAY 类型，当前的 `String` 类型无法满足。同时，应用层（`services/capsule.py`）手动做 JSON 序列化/反序列化，这种"存储为字符串的列表"模式容易在数据一致性上出错。

**Fix:**
```python
# 方案 A（推荐）：统一使用 JSON 字符串存储，明确文档
# 在 Pydantic schema 和注释中明确说明这是 JSON 字符串

# 方案 B：使用 SQLAlchemy 的 JSON 类型（需要数据库支持）
from sqlalchemy import JSON
tags: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
```

### IN-02: `CapsuleView.viewed_at` 列缺少 Mapped 类型注解

**File:** `backend/app/models/capsule_view.py:21-22`
**Issue:** `viewed_at` 使用裸的 `mapped_column(DateTime(timezone=True), ...)` 而非 `Mapped[datetime] = mapped_column(...)`，与 `id`、`user_id`、`capsule_id` 列的注解风格不一致。

**Fix:**
```python
viewed_at: Mapped[datetime] = mapped_column(
    DateTime(timezone=True), server_default=func.now(), nullable=False
)
```

### IN-03: 未使用的导入 `Any`

**File:** `backend/app/schemas/capsule.py:4`
**Issue:** `from typing import Any` 导入但文件中没有任何地方使用 `Any` 类型。

**Fix:** 删除 `from typing import Any`。

### IN-04: `json` 导入在函数内部

**File:** `backend/app/api/v1/capsules.py:390`
**Issue:** `_build_response` 函数内部使用 `import json`。虽然 Python 允许函数内导入，但按照惯例应将导入放在文件顶部。此处的 `json` 已在 `services/capsule.py` 顶部导入，API 层也应保持一致。

**Fix:** 将 `import json` 移到文件顶部的 import 区域。

### IN-05: 测试中 `test_stats_not_owner_returns_403` 未复用 `second_auth_client`

**File:** `backend/tests/test_stats.py:129-145`
**Issue:** 该测试手动注册第二个用户来测试权限检查，而不是使用 `conftest.py` 中已有的 `second_auth_client` fixture。`test_capsules.py` 中的类似测试（如 `test_delete_not_owner_returns_403`）正确使用了 `second_auth_client`。不一致的测试模式增加了维护成本，且手动注册的用户未被清理。

**Fix:**
```python
@pytest.mark.asyncio
async def test_stats_not_owner_returns_403(auth_client: AsyncClient, second_auth_client: AsyncClient):
    """Test non-owner cannot view statistics."""
    create_resp = await auth_client.post(
        "/api/v1/capsules",
        json={"title": "Test", "latitude": 0, "longitude": 0},
    )
    capsule_id = create_resp.json()["id"]

    stats_resp = await second_auth_client.get(f"/api/v1/capsules/{capsule_id}/stats")
    assert stats_resp.status_code == 403
```

---

## Previously Fixed Issues (Acknowledged)

以下之前审查中发现的问题已确认修复：

- **CR-01 (PostgreSQL 特定的 pg_insert)**：已修复。使用数据库无关的 select-then-update 模式。
- **CR-02 (Location update AttributeError)**：已修复。使用 `func.ST_X/ST_Y` 提取坐标。
- **WR-02 (datetime.utcnow deprecated)**：已修复。使用 `datetime.now(timezone.utc)`。
- **WR-03 (缺少分页验证)**：已修复。使用 `Query(1, ge=1, le=100)` 约束。
- **WR-05 (decrement_likes 负数)**：已修复。增加了 `current <= 0` 守卫。
- **IN-02 (函数内导入)**：已修复。`json` 导入已移至模块顶层。（注：API 层 `capsules.py:390` 仍有函数内导入，见 IN-04）

---

_Reviewed: 2026-04-14_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
