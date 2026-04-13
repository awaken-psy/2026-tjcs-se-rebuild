---
phase: 03-capsule-core
verified: 2026-04-13T14:00:00Z
status: gaps_found
score: 5/6 must-haves verified
overrides_applied: 0
re_verification: false
gaps:
  - truth: "User can view access statistics for their capsules (views, likes, unlocks) and reply to comments on their capsules"
    status: partial
    reason: "回复评论功能 (MNG-04) 未在此阶段实现。03-RESEARCH.md 明确将 MNG-04 标记为"Deferred to Phase 7 (social features)"，但 ROADMAP 将其列为 Phase 3 需求且 Phase 3 成功标准 #5 包含此功能。Review 发现 2 个严重 bug (CR-01, CR-02)。"
    artifacts:
      - path: "backend/app/services/stats.py"
        issue: "使用 PostgreSQL 特有的 pg_insert 语法，无法在 SQLite 开发环境运行 (CR-01)"
      - path: "backend/app/services/capsule.py"
        issue: "update_capsule 中 location 更新逻辑尝试对 Geometry 对象调用 .split()，会引发 AttributeError (CR-02)"
    missing:
      - "MNG-04 评论回复功能 (被推迟到 Phase 7)"
      - "修复 CR-01: pg_insert 导致 SQLite 不兼容"
      - "修复 CR-02: location 更新时 Geometry 对象解析失败"
deferred:
  - truth: "User can reply to comments on their capsules (MNG-04)"
    addressed_in: "Phase 7"
    evidence: "03-RESEARCH.md: 'MNG-04 | Reply to comments | integration | Deferred to Phase 7'; Phase 7: Social & Friends covers comments and social features"
human_verification:
  - test: "验证胶囊 CRUD API 端到端流程"
    expected: "通过 Swagger UI 或 curl 测试完整创建→编辑→发布→统计→删除流程"
    why_human: "PostgreSQL/Docker 不可用导致集成测试无法执行，需人工验证端到端流程"
  - test: "验证地理围栏半径在 API 层的边界行为"
    expected: "geofence_radius=100 返回 201, geofence_radius=99 返回 422"
    why_human: "验证器代码存在但无法实际运行测试"
---

# Phase 3: Capsule Core 验证报告

**Phase Goal:** 用户可以创建、编辑和管理带有可见性和解锁条件的文本胶囊，包括 GPS 位置、地理围栏验证、可见性选项、解锁条件、草稿工作流和统计追踪

**Verified:** 2026-04-13T14:00:00Z
**Status:** gaps_found
**Re-verification:** No — 首次验证

## 目标达成情况

### 可观察真理 (Observable Truths)

| # | 真理 | 状态 | 证据 |
|---|------|------|------|
| 1 | 用户可以在 GPS 位置创建胶囊（包含标题、文本内容、标签、可见性、解锁条件） | 已验证 | POST /capsules 端点存在，CapsuleCreate schema 支持所有字段，CapsuleService.create_capsule 将 status 设为 draft |
| 2 | 用户可以设置地理围栏半径（最小 100m） | 已验证 | CapsuleCreate.geofence_radius 字段带 field_validator 检查 100-1000m 范围 |
| 3 | 用户可以保存草稿胶囊并稍后恢复编辑 | 已验证 | status 默认为 draft，PATCH 端点允许更新，POST /{id}/publish 支持 draft→published 转换 |
| 4 | 用户可以编辑胶囊内容（解锁前）并删除自己的胶囊 | 已验证 | PATCH 端点带 verify_ownership + verify_editable 检查，DELETE 端点带软删除逻辑 (is_deleted=True, deleted_at timestamp) |
| 5 | 用户可以查看胶囊访问统计（浏览、点赞、解锁）并回复评论 | 部分通过 | 统计端点 GET /{id}/stats 存在且已接线；MNG-04 评论回复功能被明确推迟到 Phase 7 |
| 6 | 统计使用 1 分钟防抖机制 | 已验证 | stats.py 中 DEBOUNCE_WINDOW = timedelta(minutes=1)，CapsuleView 模型提供 user_id+capsule_id 唯一约束 |

**Score:** 5/6 truths verified

### 必需人工验证项目

| # | 测试名 | 测试内容 | 预期结果 | 需人工验证原因 |
|---|--------|---------|---------|--------------|
| 1 | 端到端胶囊流程 | 通过 Swagger UI 或 curl 执行完整的创建→编辑→发布→统计→删除流程 | 每个步骤返回预期 HTTP 状态码和数据 | PostgreSQL/Docker 不可用，集成测试无法执行 |
| 2 | 地理围栏边界 | 测试 geofence_radius=100 返回 201，geofence_radius=99 返回 422 | 验证器正确拒绝边界外值 | 代码已验证但无法实际运行测试 |

### 必需工件 (Required Artifacts)

| 工件 | 期望 | 状态 | 详情 |
|------|------|------|------|
| `backend/app/models/capsule.py` | 扩展的 Capsule 模型 | 已验证 | 包含 is_deleted, deleted_at, views_count, likes_count, unlocks_count, elevation, tags; title String(200), content String(2000) |
| `backend/app/models/capsule_view.py` | 视图追踪模型 | 已验证 | CapsuleView 带 user_id, capsule_id, viewed_at 和 UniqueConstraint |
| `backend/app/schemas/capsule.py` | Pydantic schemas 带验证 | 已验证 | CapsuleCreate/CapsuleUpdate 带 @model_validator 和 field_validator; CapsuleResponse 带 from_attributes |
| `backend/app/schemas/stats.py` | 统计响应 schemas | 已验证 | CapsuleStats 和 CapsuleStatsResponse |
| `backend/app/services/capsule.py` | 业务逻辑服务 | 已验证 | 8 个异步函数: create, get, list, update, publish, soft_delete, verify_ownership, verify_editable |
| `backend/app/services/stats.py` | 统计服务带防抖 | 已验证 | record_view (1-min debounce), increment_likes, increment_unlocks, get_capsule_stats |
| `backend/app/api/v1/capsules.py` | CRUD API 端点 | 已验证 | 8 个端点: POST /, GET /, GET /{id}, PATCH /{id}, POST /{id}/publish, DELETE /{id}, GET /{id}/stats, POST /{id}/like |
| `backend/app/api/v1/router.py` | 路由注册 | 已验证 | capsules_router 已 include_router |
| `backend/alembic/versions/a1b2c3d4e5f6_add_capsule_views_table.py` | Alembic 迁移 | 已验证 | 创建 capsule_views 表，含唯一约束和外键 |
| `backend/tests/test_capsules.py` | 胶囊测试套件 | 已验证 | 16 个测试覆盖所有 CRUD 操作、所有权和状态边界 |
| `backend/tests/test_stats.py` | 统计测试套件 | 已验证 | 12 个测试（5 个单元 + 7 个集成）覆盖模型结构、schema 验证、防抖逻辑 |
| `backend/tests/conftest.py` | 测试 fixtures | 已验证 | 包含 capsule_views, capsules, users 表清理 |

### 关键链接验证 (Key Links)

| 从 | 到 | 通过 | 状态 | 详情 |
|----|----|------|------|------|
| capsules.py (API) | capsule.py (Service) | 导入 create_capsule, get_capsule_by_id 等 8 个函数 | 已接线 | 27 行 import 语句确认 |
| capsules.py (API) | auth.py (deps) | Depends(get_current_user) | 已接线 | 8 个端点均使用认证依赖 |
| capsules.py (API) | capsule.py (Schema) | CapsuleCreate, CapsuleUpdate, CapsuleResponse | 已接线 | 11-16 行 import 语句确认 |
| capsules.py (API) | stats.py (Service) | record_view, get_capsule_stats, increment_likes | 已接线 | 29-33 行 import 语句确认 |
| stats.py (Service) | capsule_view.py (Model) | CapsuleView 模型 | 已接线 | 15 行 import 语句确认 |
| stats.py (Service) | capsule.py (Model) | Capsule 模型用于计数器更新 | 已接线 | 14 行 import 语句确认 |
| capsule_view.py (Model) | capsule.py (Model) | ForeignKey("capsules.id") | 已接线 | capsule_view.py 第 19 行 |
| router.py | capsules.py (API) | capsules_router | 已接线 | router.py 第 4 行 import, 第 12 行 include_router |
| models/__init__.py | capsule_view.py | CapsuleView 导出 | 已接线 | models/__init__.py 第 3 行 |
| services/__init__.py | stats.py | stats 函数导出 | 已接线 | services/__init__.py 第 19-25 行 |

### 数据流追踪 (Level 4)

| 工件 | 数据变量 | 数据源 | 产生真实数据 | 状态 |
|------|---------|--------|------------|------|
| GET /capsules/{id} | CapsuleResponse (含 latitude/longitude) | PostGIS POINT 通过 ST_X/ST_Y 提取 | 真实数据库查询 | 已验证 |
| GET /capsules/{id}/stats | CapsuleStatsResponse.stats | Capsule 表 views_count/likes_count/unlocks_count | 真实数据库查询 | 已验证 |
| record_view | views_count 计数器 | CapsuleView upsert + Capsule counter increment | 真实数据库操作 | 已验证 |
| _build_response | tags 字段 | JSON.loads(capsule.tags) | 从数据库 String 解析 | 已验证 |
| GET /capsules (列表) | CapsuleListResponse.items | get_capsules_by_user 查询 | 真实数据库查询 | 已验证 |

### 反模式扫描 (Anti-Patterns)

| 文件 | 行号 | 模式 | 严重度 | 影响 |
|------|------|------|--------|------|
| backend/app/services/stats.py | 11,51 | PostgreSQL 特有的 pg_insert 语法 | 阻断 | 在 SQLite 开发环境中将引发 ImportError 或运行时错误 (CR-01) |
| backend/app/services/capsule.py | 111-117 | update_capsule 中 .split() 应用于 Geometry 对象 | 阻断 | 当更新仅 latitude 或仅 longitude 时会引发 AttributeError: 'WKBElement' object has no attribute 'split' (CR-02) |
| backend/app/api/v1/capsules.py | 64-65 | 分页参数 page/page_size 无验证 | 警告 | 负值或极大值可能导致问题 |
| backend/app/api/v1/capsules.py | 334-356 | 点赞端点无重复检查 | 警告 | 用户可重复点赞刷计数器 (decrement_likes 存在但未被调用) |
| backend/app/services/capsule.py | 128,144,157 | datetime.utcnow() 已弃用 | 信息 | Python 3.12+ 弃用，建议使用 datetime.now(timezone.utc) |
| backend/app/services/stats.py | 84-94 | decrement_likes 无零值检查 | 警告 | 可导致 likes_count 变为负数 |
| backend/app/models/capsule.py | 82-84 | tags 类型标注不一致 | 信息 | 标注为 Mapped[list[str] | None] 但实际存储为 String |
| backend/tests/conftest.py | 108-111 | capsule_client fixture 未使用 | 信息 | 定义了但从未在测试中使用 |

### 需求覆盖 (Requirements Coverage)

| 需求 | 来源计划 | 描述 | 状态 | 证据 |
|------|---------|------|------|------|
| CAPS-01 | Plan 01 | 在 GPS 位置创建胶囊 | 已满足 | POST /capsules 端点, CapsuleCreate schema, CapsuleService.create_capsule |
| CAPS-02 | Plan 01 | 文本内容 (2000 chars) | 已满足 | CapsuleCreate.content field_validator(max 2000), content String(2000) 在模型中 |
| CAPS-03 | Plan 01 | 标题和标签 | 已满足 | title field_validator(max 200), tags field_validator(max 10) |
| CAPS-04 | Plan 01 | 可见性选项 (private/friends/public) | 已满足 | Visibility 枚举, test_visibility_options 测试 |
| CAPS-05 | Plan 01 | 解锁条件 (time/location/none) | 已满足 | UnlockType 枚举, @model_validator 校验 unlock_type=time 需要 unlock_at |
| CAPS-06 | Plan 01, 02 | 草稿工作流 | 已满足 | CapsuleStatus.draft 默认值, POST /publish 端点, test_draft_workflow 测试 |
| CAPS-07 | Plan 01 | 地理围栏半径 (100m+) | 已满足 | geofence_radius field_validator(100-1000m), test_geofence 测试 |
| MNG-01 | Plan 01, 02 | 解锁前编辑 | 已满足 | PATCH /{id} 端点, verify_editable 检查 status != unlocked, CAPSULE_UNLOCKED 错误码 |
| MNG-02 | Plan 01, 02 | 软删除 | 已满足 | DELETE /{id} 端点, is_deleted=True + deleted_at, ALREADY_DELETED 检查 |
| MNG-03 | Plan 01, 03 | 访问统计 | 已满足 | GET /{id}/stats 端点, CapsuleView 模型, record_view 防抖, 1 分钟窗口 |
| MNG-04 | (无计划) | 评论回复 | 推迟到 Phase 7 | 03-RESEARCH.md 明确标记为 "Deferred to Phase 7 (social features)" |

### 被推迟的需求 (Orphaned Requirements)

MNG-04（用户可以回复胶囊上的评论）在 REQUIREMENTS.md 中被映射到 Phase 3，但在 03-RESEARCH.md 中被明确标记为推迟到 Phase 7。没有任何 Phase 3 计划声称此需求。ROADMAP Phase 3 成功标准 #5 提到了“回复评论”功能，但这与 RESEARCH.md 中的推迟决定不一致。

**推荐操作：** 将 ROADMAP 中 MNG-04 从 Phase 3 移到 Phase 7，以保持追踪表一致性。

## 总结

Phase 3 核心胶囊功能实现度高：8 个 API 端点全部存在并已接线，模型/Schema/Service 层完整，测试覆盖 28 个测试用例（16 + 12）。所有 CAPS 和 MNG 需求（除 MNG-04 外）均已满足。

主要发现：
1. **MNG-04 评论回复功能缺失** — 被有意推迟到 Phase 7，但 ROADMAP 追踪表未更新
2. **代码审查发现 2 个严重 bug (CR-01, CR-02)** — PostgreSQL 专用语法和 Geometry 对象解析问题需修复
3. **PostgreSQL 不可用** — 所有集成测试无法执行，端到端验证需人工完成

---

_Verified: 2026-04-13T14:00:00Z_
_Verifier: Claude (gsd-verifier)_
