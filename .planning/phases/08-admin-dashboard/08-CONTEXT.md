# Phase 8: Admin Dashboard - Context

**Gathered:** 2026-04-15
**Status:** Ready for planning

<domain>
## Phase Boundary

实现管理员后台功能，包括：
- 内容审核（处理用户举报）
- 用户管理（查看、封禁、解封）
- 系统统计（用户数、胶囊数、DAU、解锁事件）
- 管理操作日志

**不包含：**
- 实时聊天监管（Out of Scope）
- 胶囊发布前审核（用户选择仅举报后审核）
- 复杂数据分析/图表（核心指标足够）

</domain>

<decisions>
## Implementation Decisions

### 前端平台与集成
- **D-01:** 管理后台集成到现有移动端 App，不单独搭建 Web 应用
- **D-02:** 管理入口位于「我的」页面内，管理员可见「管理入口」按钮
- **D-03:** 点击管理入口进入管理页面，包含举报审核、用户管理、统计数据三个子页面
- **D-04:** 复用现有 React Native Paper 组件库和 Zustand 状态管理

### 审核机制
- **D-05:** 公开胶囊发布时无需审核，直接进入 published 状态
- **D-06:** 仅用户举报后进入审核流程，管理员处理举报时做决策
- **D-07:** 审核界面为举报列表视图，按举报时间倒序排列待处理举报

### 举报处理动作
- **D-08:** 管理员可驳回举报（无操作，举报状态变为 reviewed）
- **D-09:** 管理员可确认举报，选择以下一个或多个动作：
  - 删除胶囊（软删除 is_deleted=true）
  - 警告创建者（发送系统通知）
  - 封禁创建者（is_active=false）
- **D-10:** 举报处理后，通知举报者处理结果（推送 + 应用内通知）

### 用户封禁逻辑
- **D-11:** 被封禁用户（is_active=false）无法登录，API 返回 403 Forbidden
- **D-12:** 封禁为永久性，需管理员手动解封
- **D-13:** 解封后用户恢复正常登录和使用

### 用户管理
- **D-14:** 管理员可通过用户 ID、邮箱、手机号精确搜索用户
- **D-15:** 用户列表显示：ID、昵称、邮箱、注册时间、状态（正常/封禁）
- **D-16:** 管理员可封禁/解封用户

### 管理操作日志
- **D-17:** 记录所有管理操作：审核举报、封禁用户、解封用户
- **D-18:** 日志字段：id、admin_id、action_type、target_type、target_id、created_at
- **D-19:** action_type 枚举：report_dismiss、report_confirm_capsule_delete、report_confirm_user_warn、report_confirm_user_ban、user_ban、user_unban
- **D-20:** 管理员可查看操作日志列表，按时间倒序分页

### 系统统计
- **D-21:** 展示四个核心指标卡片：总用户数、总胶囊数、今日活跃用户、今日解锁事件
- **D-22:** 数据实时查询数据库计算（不做预计算缓存）
- **D-23:** 今日活跃用户定义：当日有登录行为的用户数

### Claude's Discretion
- 管理页面的具体 UI 布局和样式
- 举报列表每页显示条数（默认 20）
- 操作日志保留期限

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 项目规范
- `.planning/PROJECT.md` — 项目愿景、技术栈、约束条件
- `.planning/REQUIREMENTS.md` — 需求列表，ADMN-01 ~ ADMN-05 映射到此阶段
- `.planning/ROADMAP.md` — Phase 8 Success Criteria 定义

### 先前阶段上下文
- `.planning/phases/07-social-friends/07-CONTEXT.md` — 好友系统、举报 API 基础
- `.planning/phases/06-map-discovery/06-CONTEXT.md` — 前端架构、导航结构
- `.planning/phases/02-auth-identity/02-CONTEXT.md` — 角色系统、认证依赖

### 数据模型
- `backend/app/models/user.py` — User 模型，role 字段、is_active 字段已存在
- `backend/app/models/report.py` — Report 模型，status 枚举已存在
- `backend/app/models/capsule.py` — Capsule 模型，is_deleted 字段已存在

### 认证与授权
- `backend/app/api/deps/auth.py` — require_role(UserRole.admin) 管理员权限检查

### 前端架构
- `frontend/app/(tabs)/profile.tsx` — 「我的」页面，添加管理入口
- `frontend/src/stores/` — Zustand store 模式

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **UserRole Enum**: 已有 user/admin 两种角色
- **is_active Field**: User 模型已有，可直接用于封禁逻辑
- **require_role()**: 认证依赖已实现管理员权限检查
- **Report Model**: 已有 pending/reviewed/resolved 状态
- **Capsule.is_deleted**: 已有软删除字段
- **React Native Paper**: UI 组件库已引入
- **Zustand**: 状态管理已引入

### Established Patterns
- **API 端点模式**: 参考 reports.py、bookmarks.py
- **认证**: `Depends(require_role(UserRole.admin))` 保护管理 API
- **分页**: page/page_size 参数 + offset/limit + total count
- **错误响应**: `{"detail": "...", "code": "..."}` 格式
- **软删除**: is_deleted=true，不物理删除

### Integration Points
- **路由注册**: `backend/app/api/v1/router.py` 添加 admin.py 路由
- **数据库迁移**: 创建 admin_logs 表
- **前端导航**: `frontend/app/(tabs)/profile.tsx` 添加管理入口
- **推送通知**: 复用现有 PushService 发送处理结果通知

### Missing Components
- **AdminLog Model**: 需新建模型记录管理操作
- **Admin API**: 需创建 admin.py（举报处理、用户管理、统计、日志）
- **前端管理页面**: 需创建管理入口页面和三个子页面
- **系统通知**: 需实现警告创建者的通知机制

</code_context>

<specifics>
## Specific Ideas

- 管理入口使用 Shield 图标或 Settings 图标
- 举报列表每项显示：胶囊标题、举报原因、举报时间、举报者昵称
- 统计卡片使用简洁数字展示 + 小图标
- 操作确认使用 React Native Paper Dialog

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 08-admin-dashboard*
*Context gathered: 2026-04-15*
