# Phase 5: Unlock & Push - Technical Research

**Researched:** 2026-04-14
**Status:** Complete

<research>
## Research Summary

Phase 5 实现胶囊解锁循环和推送通知，涉及四个核心领域：
1. **定时解锁** — APScheduler cron 任务每分钟检查过期胶囊
2. **地点解锁** — 前端位置上报 + 后端 PostGIS ST_DWithin 空间查询
3. **推送通知** — JPush 集成（Mock/生产双实现，复用 SMS 模式）
4. **收藏功能** — 精简 Bookmark 模型，为解锁推送服务

</research>

<architecture>
## Architecture Decisions

### 新建文件清单

| 文件 | 用途 |
|------|------|
| `backend/app/services/push.py` | PushService 抽象 + MockPushService + JPushService |
| `backend/app/services/unlock.py` | 解锁业务逻辑（时间解锁、地点解锁、附近胶囊查询） |
| `backend/app/api/v1/unlock.py` | 解锁相关 API 路由 |
| `backend/app/api/v1/bookmarks.py` | 收藏 API（POST/DELETE） |
| `backend/app/api/v1/checkin.py` | 位置上报 API |
| `backend/app/schemas/bookmark.py` | Bookmark Pydantic schemas |
| `backend/app/schemas/unlock.py` | Unlock/Checkin Pydantic schemas |
| `backend/app/models/bookmark.py` | Bookmark 数据模型 |
| `migrations/versions/xxx_create_bookmarks.py` | Alembic 迁移 |

### 复用现有模式

| 模式 | 来源 | 应用于 |
|------|------|--------|
| Mock + 生产双实现 | `app/services/sms.py` | PushService (MockPushService / JPushService) |
| APScheduler cron | `app/main.py` (daily_cleanup) | 定时解锁任务 (every_minute_unlock) |
| 服务工厂函数 | `get_sms_service()` | `get_push_service()` |
| 认证保护路由 | `Depends(get_current_user)` | 所有新 API |
| 异步数据库操作 | AsyncSession + await | 解锁查询、收藏操作 |
| 错误响应格式 | `{detail, code, field?}` | 所有新错误 |

### 数据模型变更

**Bookmark 模型（新建）:**
```python
class Bookmark(Base):
    __tablename__ = "bookmarks"
    id: Mapped[int]
    user_id: Mapped[int]  # FK -> users.id
    capsule_id: Mapped[int]  # FK -> capsules.id
    created_at: Mapped[datetime]
    # UniqueConstraint("user_id", "capsule_id")
```

**Capsule 模型无需变更** — 现有字段已覆盖所有需求：
- `status` (draft/pending/published/unlocked) — 解锁时更新 published → unlocked
- `unlock_type` (time/location/none) — 区分解锁方式
- `unlock_at` (DateTime) — 时间触发阈值
- `location` (POINT geometry) + `geofence_radius` — 地理围栏
- `DeviceToken` 模型已就绪 — 推送目标

### APScheduler 定时解锁

在 `main.py` lifespan 中添加新任务：
```python
scheduler.add_job(
    time_unlock_check,
    CronTrigger(minute="*"),  # 每分钟执行
    id="time_unlock_check",
    name="Check and unlock time-triggered capsules",
    replace_existing=True,
)
```

`time_unlock_check()` 逻辑（参考 cleanup.py 模式）:
1. 查询 `status=published AND unlock_type='time' AND unlock_at <= now()`
2. 批量更新 `status → unlocked`
3. 对每个解锁的胶囊，查询创建者和所有收藏者的 device_tokens
4. 调用 PushService 批量推送

### 地理围栏解锁

**前端**（Phase 5 后端不涉及，但 API 设计需要配合）:
- 持续调用 `POST /api/v1/checkin` 每 30 秒上报 GPS 坐标
- 后端返回附近可解锁胶囊列表

**后端 checkin 流程:**
```
POST /api/v1/checkin {latitude, longitude}
  → 限流检查（30 秒窗口）
  → ST_DWithin 查询 1km 范围内 published 胶囊
  → 对 location/none 类型：检查用户是否在 geofence_radius 内
  → 返回可解锁胶囊列表（仅 title + tags）
```

**PostGIS ST_DWithin 查询:**
```sql
SELECT id, title, tags, unlock_type, geofence_radius,
       ST_Distance(
           ST_Transform(location, 3857),
           ST_Transform(ST_SetSRID(ST_MakePoint(:lng, :lat), 4326), 3857)
       ) as distance_meters
FROM capsules
WHERE status = 'published'
  AND is_deleted = false
  AND (
      (unlock_type = 'time' AND unlock_at <= now())
      OR unlock_type IN ('location', 'none')
  )
  AND ST_DWithin(
      location::geography,
      ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography,
      1000  -- 1km
  )
```

### 批量解锁 API

用户点击"打开胶囊"时调用：
```
POST /api/v1/unlock/batch {capsule_ids: [1, 2, 3]}
  → 验证用户在 geofence 内（对 location 类型）
  → 更新 status → unlocked
  → 触发推送通知
  → 返回完整内容
```

</architecture>

<risks>
## Risks and Mitigations

### Risk 1: ST_DWithin 性能
**Risk:** 大量胶囊时空间查询可能较慢。
**Mitigation:** `idx_capsules_location` GIST 索引已在 Capsule 模型中定义。1km 范围限制天然约束结果集。

### Risk 2: APScheduler 多实例冲突
**Risk:** 多个 worker 时 cron 任务可能重复执行。
**Mitigation:** 使用 SQLAlchemy advisory lock 或 job-level idempotency（UPDATE WHERE status='published' 自然幂等）。

### Risk 3: JPush API 不可用
**Risk:** 生产环境 JPush 可能失败。
**Mitigation:** D-20 明确：推送失败仅记录日志，不重试。App 前台主动拉取作为兜底（PUSH-04）。

### Risk 4: 收藏功能扩展
**Risk:** Phase 5 的精简收藏可能无法满足 Phase 7 的社交需求。
**Mitigation:** Bookmark 模型设计通用（user_id + capsule_id），Phase 7 可添加评论/点赞等关联。

</risks>

<validation>
## Validation Architecture

### Dimension 1: Unit Tests
- PushService: Mock 和 JPush 实现的 send_notification 方法
- UnlockService: 时间解锁查询、地点解锁验证、附近胶囊查询
- BookmarkService: 收藏/取消收藏的增删查

### Dimension 2: Integration Tests
- 定时解锁: 创建已过期胶囊 → 等待 cron → 验证 status=unlocked
- 地点解锁: 模拟 GPS 坐标 → 验证 ST_DWithin 返回正确胶囊
- 批量解锁: 验证 location 类型需要围栏验证，time/none 类型直接解锁

### Dimension 3: API Tests
- POST /api/v1/bookmarks — 重复收藏返回 409
- DELETE /api/v1/bookmarks/{capsule_id} — 未收藏返回 404
- POST /api/v1/checkin — 限流返回 429
- POST /api/v1/unlock/batch — 权限和围栏验证

### Dimension 4: E2E Scenarios
- 完整解锁循环: 创建胶囊 → 设置时间 → 等待 → 推送 → 查看内容
- 地点解锁循环: 创建胶囊 → 前端移动 → checkin → 预览 → 点击打开 → 推送

</validation>

<requirements_traceability>
## Requirements Traceability

| Requirement | Coverage |
|-------------|----------|
| UNLK-01: Time-triggered unlock | `app/services/unlock.py` (time_unlock_check cron) |
| UNLK-02: Location-triggered unlock | `app/api/v1/checkin.py` + ST_DWithin |
| UNLK-03: View full content | `app/api/v1/unlock.py` (GET /{id} 已存在，unlock 后可查看) |
| UNLK-04: Push on unlock | `app/services/push.py` + unlock 流程中调用 |
| UNLK-05: Nearby unlockable list | `app/api/v1/checkin.py` 返回列表 |
| PUSH-01: Time-trigger push | time_unlock_check → PushService |
| PUSH-02: Location-trigger push | checkin → unlock → PushService |
| PUSH-03: JPush integration | JPushService 实现 + config 配置 |
| PUSH-04: Works without push | 前台 checkin + 主动拉取已有胶囊列表 |

</requirements_traceability>

---

*Phase: 05-unlock-push*
*Research completed: 2026-04-14*
