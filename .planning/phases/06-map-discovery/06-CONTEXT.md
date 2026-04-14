# Phase 6: Map & Discovery - Context

**Gathered:** 2026-04-14
**Status:** Ready for planning

<domain>
## Phase Boundary

用户在校园地图上空间化地发现胶囊，并在时间轴中浏览自己的胶囊。包含：
- **前端项目初始化**（Expo + 导航 + 认证 + API 客户端）— Phase 6 包含完整前端搭建
- **地图功能** — 高德地图 SDK、胶囊 Pin、边界框查询、筛选器、热力图
- **时间轴功能** — 垂直时间轴列表、排序切换、胶囊卡片
- **后端地图 API** — 边界框查询、热力图数据、筛选扩展

**不包含：** 社交互动（Phase 7 评论/点赞/好友）、管理审核（Phase 8）、胶囊创建/编辑（Phase 3 已完成）

</domain>

<decisions>
## Implementation Decisions

### 前端项目初始化
- **D-01:** 使用 Expo 初始化 React Native 项目（快速开发 + 简化原生模块配置）
- **D-02:** 底部 Tab 导航结构：地图 | 时间轴 | 我的 | 设置
- **D-03:** UI 组件库使用 React Native Paper（成熟稳定 + 主题系统）
- **D-04:** 全局状态管理使用 Zustand（轻量简洁 + 学习成本低）
- **D-05:** HTTP 客户端使用 axios + 拦截器（自动 JWT Token 附加/刷新/错误处理）
- **D-06:** JWT Token 使用 expo-secure-store 存储（安全 + SRS 要求）
- **D-07:** API 地址使用环境变量配置（Expo app.json extra 字段）
- **D-08:** App 启动流程：检查 Token → 有效直接进入主页 / 无效跳转登录页

### 地图 API 设计
- **D-09:** 新建独立路由 `app/api/v1/map.py`（职责清晰，不污染现有 capsules.py）
- **D-10:** 地图胶囊查询：GET /map/capsules?sw_lat=&sw_lng=&ne_lat=&ne_lng=&zoom=&tags=&status=
- **D-11:** 热力图数据：GET /map/heatmap 返回全局预计算密度数组 [{lat, lng, intensity}]
- **D-12:** 热力图后端聚合：定时预计算（每5分钟），校园级网格（~100m x 100m）
- **D-13:** 高德地图 SDK：React Native SDK（原生渲染，性能好）

### 地图交互体验
- **D-14:** Pin 区分锁定/解锁状态：由 Claude 的裁量权决定（UI 研究阶段设计）
- **D-15:** 点击 Pin 后：底部弹出半屏卡片（Bottom Sheet）显示胶囊摘要
- **D-16:** 筛选器位置：顶部筛选栏（标签 + 解锁状态筛选）
- **D-17:** Pin 聚合：使用高德地图 SDK 自带的聚合功能

### 时间轴视图
- **D-18:** 展示形式：垂直时间轴列表（左侧时间线 + 右侧卡片）
- **D-19:** 排序方式：默认创建时间，用户可切换排序维度
- **D-20:** 后端 API：扩展现有 GET /capsules 端点，添加 sort_by 参数
- **D-21:** 卡片信息：标题 + 标签 + 时间 + 状态 + 预览图

### 热力图实现
- **D-22:** 网格粒度：校园级网格（~100m x 100m）
- **D-23:** 触发方式：手动开关触发（地图上有"热力图"按钮）

### Claude's Discretion
- Pin 样式（颜色/形状/大小区分锁定状态）
- 前端样式方案（StyleSheet / NativeWind）— 用户将引入前端 skill 指导
- 热力图视觉风格（颜色渐变、透明度）
- 时间轴卡片的具体样式细节

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 项目规范
- `.planning/PROJECT.md` — 项目愿景、技术栈、约束条件
- `.planning/REQUIREMENTS.md` — 需求列表，MAP-01 ~ MAP-05 映射到此阶段
- `.planning/ROADMAP.md` — Phase 6 Success Criteria 定义

### 先前阶段上下文
- `.planning/phases/05-unlock-push/05-CONTEXT.md` — 解锁机制，checkin API 已实现 ST_DWithin
- `.planning/phases/03-capsule-core/03-CONTEXT.md` — 胶囊模型，状态机，tags 字段
- `.planning/phases/02-auth-identity/02-CONTEXT.md` — 认证 API，JWT 流程

### 代码参考
- `backend/app/api/v1/checkin.py` — ST_DWithin 地理查询模式，可复用
- `backend/app/api/v1/capsules.py` — 现有胶囊 CRUD API，需扩展排序参数
- `backend/app/models/capsule.py` — Capsule 模型（location, tags, status, visibility）
- `backend/app/config.py` — 配置管理，可扩展高德地图 API Key
- `backend/app/main.py` — APScheduler 已配置，可添加热力图预计算任务

### 外部参考
- SRS 文档：`G10-码到成功队-时光胶囊-SRS.md` — 原始需求规格

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/app/api/v1/checkin.py` — `_build_user_point()` 和 `ST_DWithin` 查询模式可直接复用
- `backend/app/models/capsule.py` — Capsule.location (Geometry POINT)，已有 spatial index
- `backend/app/services/capsule.py` — 现有胶囊服务层
- `backend/app/config.py` — Settings 模式，可扩展 GAODE_API_KEY

### Established Patterns
- 分层架构：`app/api/`（路由）、`app/models/`（数据模型）、`app/schemas/`（Pydantic）、`app/services/`（业务逻辑）
- 异步数据库操作：AsyncSession + await
- 认证保护路由：`Depends(get_current_user)`
- 错误响应：统一格式 `{detail, code, field?}`
- Mock + 生产双实现：SMS/Push 服务模式

### Integration Points
- 新建 `backend/app/api/v1/map.py` — 地图相关 API
- 扩展 `backend/app/api/v1/capsules.py` — 添加 sort_by 参数
- 新建 `backend/app/services/heatmap.py` — 热力图预计算服务
- 前端项目初始化：`frontend/` 目录（新建）

### 前端未初始化
- React Native 项目尚未建立（`frontend/` 目录不存在）
- Phase 6 是第一个涉及前端 UI 的阶段
- 前端初始化包含：Expo 项目、导航框架、认证流程、API 客户端

</code_context>

<specifics>
## Specific Ideas

- 前端项目在 Phase 6 内部初始化，保持连贯性
- 地图和时间轴作为两个主要功能并列于底部 Tab
- 用户将引入前端 skill 指导具体实现风格
- 热力图手动触发，不默认开启，减少视觉干扰

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 06-map-discovery*
*Context gathered: 2026-04-14*