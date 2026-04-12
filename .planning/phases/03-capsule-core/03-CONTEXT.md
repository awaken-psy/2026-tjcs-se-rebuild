# Phase 3: Capsule Core - Context

**Gathered:** 2026-04-13
**Status:** Ready for planning

<domain>
## Phase Boundary

用户可以创建、编辑和管理文本胶囊(图片延后到 Phase 4),设置可见性和解锁条件,在 GPS 位置创建胶囊。包含:
- 胶囊创建(标题、文字内容、标签、可见性、解锁条件)
- 草稿保存与恢复
- 地理围栏半径设置
- 胶囊编辑(解锁前可编辑所有字段,解锁后完全锁定)
- 胶囊删除(软删除,30 天后永久删除)
- 胶囊可见性变更(立即生效,无需审核)
- 访问统计(查看、点赞、解锁,带防抖)

**不包含:** 图片上传(Phase 4)、解锁触发逻辑(Phase 5)、地图展示(Phase 6)、社交功能(Phase 7)、管理审核(Phase 8)

</domain>

<decisions>
## Implementation Decisions

### 草稿与发布流程
- **D-01:** 自动保存 + 手动提交:输入内容自动保存为草稿,用户点击"发布"时正式提交
- **D-02:** 草稿列表与胶囊列表分开显示
- **D-03:** draft → published:用户点击"发布"按钮立即变为 published,无需审核

### Pending 状态使用
- **D-04:** pending 状态保留在模型中,但**不在发布流程使用**,为 Phase 8 的举报功能预留
- **D-05:** 举报功能(Phase 8)可以将违规胶囊设为 pending,等待管理员审核

### 状态转换规则
- **D-06:** draft(草稿) → published(已发布):用户点击"发布"立即转换
- **D-07:** published(已发布,锁未开启) → unlocked(已解锁):时间/地点条件满足后自动转换(Phase 5)
- **D-08:** visibility = "private" 的胶囊,状态可以是 published(私有胶囊不会解锁给其他人查看,权限控制通过 visibility)

### 地理围栏半径
- **D-09:** 最小半径:100m(固定要求)
- **D-10:** 最大半径:1000m
- **D-11:** 用户可设置 100m - 1000m 范围内的任意半径

### 解锁条件
- **D-12:** unlock_type = "none" 时,胶囊立即可解锁(创建发布后,任何人到达位置即可立即查看完整内容)
- **D-13:** unlock_type = "time" 时,unlock_at 字段设置具体日期时间
- **D-14:** unlock_type = "location" 时,进入围栏半径后解锁(Phase 5 实现)

### 可见性变更审核
- **D-15:** 私有胶囊改为公开:立即生效,无需审核
- **D-16:** 管理员在 Phase 8 实现审核队列后可事后审核并下架违规内容

### 胶囊编辑限制
- **D-17:** 解锁前(status != unlocked):所有字段可编辑(title, content, tags, visibility, location, geofence_radius, unlock_type, unlock_at)
- **D-18:** 解锁后(status = unlocked):所有字段完全锁定,不可修改任何内容
- **D-19:** 确保编辑 API 检查 status,解锁后返回 403 Forbidden

### 访问统计更新
- **D-20:** 防抖处理:同一用户短时间内多次查看只计一次
- **D-21:** 点赞数(likes_count)和解锁数(unlocks_count)立即更新
- **D-22:** 查看次数(view_count)使用防抖,同一用户 1 分钟内多次查看只计一次

### 软删除
- **D-23:** 软删除后保留 30 天,过期后自动硬删除
- **D-24:** 软删除使用 is_deleted 字段(或 status = "deleted")
- **D-25:** Phase 8 实现定时任务清理过期软删除记录

### 标签系统
- **D-26:** 最多 10 个标签
- **D-27:** 提供预设标签(图书馆、食堂、运动场、回忆、毕业等校园常见标签)
- **D-28:** 用户可以选择预设标签或自定义标签

### 字段长度限制
- **D-29:** 标题:200 字符(需要数据库迁移,从 100 字符扩展)
- **D-30:** 内容:2000 字符(需要数据库迁移,从 1000 字符扩展)

### 地理信息
- **D-31:** 存储 GPS 坐标(GCJ-02)、海拔信息和围栏半径
- **D-32:** 添加 elevation(海拔)字段到 Capsule 模型(需要数据库迁移)

### 同一位置多胶囊
- **D-33:** 允许同一 GPS 位置创建多个胶囊,不做唯一性约束

### Claude's Discretion
- 前端地理坐标转换:如果设备返回 WGS-84,可使用转换库在前端或后端转换为 GCJ-02
- 草稿自动保存频率:前端实现,建议每 30 秒或离开页面时保存
- 防抖实现方式:使用 Redis 缓存或数据库时间戳判断

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 项目规范
- `.planning/PROJECT.md` — 项目愿景、技术栈、约束条件
- `.planning/REQUIREMENTS.md` — 需求列表,CAPS-01 ~ CAPS-07, MNG-01 ~ MNG-04 映射到此阶段
- `.planning/ROADMAP.md` — Phase 3 Success Criteria 定义

### 外部参考
- SRS 文档:`G10-码到成功队-时光胶囊-SRS.md` — 原始需求规格,可参考但不完全遵守

### 数据库设计
- `.planning/phases/01-foundation/01-CONTEXT.md` — 初始 Schema 设计,包含 capsules 表结构

### 认证集成
- `.planning/phases/02-auth-identity/02-CONTEXT.md` — 认证与权限,胶囊 API 需要使用 get_current_user

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/app/models/capsule.py` — Capsule 模型已定义,包含基础字段和关系
- `backend/app/api/deps/auth.py` — get_current_user 依赖,用于胶囊所有者验证
- `backend/app/api/v1/router.py` — API 路由注册入口
- `backend/app/database.py` — 异步数据库连接和 AsyncSession

### Established Patterns
- 分层架构:`app/api/`(路由)、`app/models/`(数据模型)、`app/schemas/`(Pydantic 模型)、`app/services/`(业务逻辑)
- 异步数据库操作:AsyncSession + await
- 认证保护路由:使用 `Depends(get_current_user)` 装饰器
- 错误响应:统一格式 `{detail, code, field?}` (Phase 2, D-17)

### Integration Points
- 胶囊 API 将挂载 `app/api/v1/capsules/`(新建)
- 需要 Alembic 迁移添加 elevation 字段
- 需要 Alembic 迁移扩展 title 字段(100 → 200 字符)
- 需要 Alembic 迁移扩展 content 字段(1000 → 2000 字符)
- 权限验证:胶囊创建者才能编辑/删除自己的胶囊

</code_context>

<specifics>
## Specific Ideas

- 草稿自动保存提升用户体验,避免意外丢失
- 标签系统提供预设选项,降低用户选择成本
- 解锁后完全锁定保持胶囊的原始性,符合"时光胶囊"概念
- 同一位置允许多胶囊,支持不同时间、不同内容的回忆记录

</specifics>

<deferred>
## Deferred Ideas

- **Pending 审核流程** — 为 Phase 8 的举报功能预留
- **图片上传** — Phase 4 实现
- **解锁触发逻辑** — Phase 5 实现(APScheduler cron,地理围栏验证)
- **地图展示** — Phase 6 实现(高德地图 SDK)
- **社交功能(点赞、评论、收藏)** — Phase 7 实现
- **管理审核队列** — Phase 8 实现

---

*Phase: 03-capsule-core*
*Context gathered: 2026-04-13*
