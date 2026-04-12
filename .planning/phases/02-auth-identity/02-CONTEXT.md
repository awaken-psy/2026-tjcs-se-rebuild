# Phase 2: Auth & Identity - Context

**Gathered:** 2026-04-13
**Status:** Ready for planning

<domain>
## Phase Boundary

用户注册、登录、JWT会话管理、个人资料管理。包含：
- 邮箱/密码注册与登录
- 手机/SMS验证码注册与登录
- JWT会话持久化与刷新
- 登出与密码重置
- 角色区分（用户/管理员）
- 个人资料编辑
- 密码重置
- API响应规范化

**不包含：** 好友系统、社交功能、媒体上传（头像）、管理后台

</domain>

<decisions>
## Implementation Decisions

### 认证方式与流程
- **D-01:** 邮箱注册一步完成，发送验证邮件；手机注册需短信验证码确认 — 独立注册路径
- **D-02:** 手机验证码使用阿里云短信服务
- **D-03:** 密码强度：长度 >=8，必须包含数字和字母

- **D-04:** 短信服务商：开发阶段可使用 Mock 短信服务（固定验证码 123456），生产环境对接阿里云短信

### 会话管理与安全
- **D-05:** JWT 存储： HttpOnly Cookie（后端设置，前端无需手动管理，防 XSS）
- **D-06:** Token 过期： Access Token 1小时，Refresh Token 30天
- **D-07:** 刷新机制：轮换刷新（每次刷新返回新 AT 和新 RT，旧 token 立即失效）
- **D-08:** 登录限制：账户锁定（记录失败次数，5次失败后锁定账户15分钟）
- **D-09:** 登出机制：Token 黑名单（后端维护，登出时将 refresh token 加入黑名单）
- **D-10:** 多设备登录：允许多设备同时登录

### 密码重置
- **D-11:** 密码重置：邮箱重置链接（包含 JWT，5分钟有效）

### 用户资料与角色
- **D-12:** 资料字段：扩展资料（display_name, bio, avatar_url）— 需数据库迁移添加 bio 字段
- **D-13:** 头像上传：延后至 Phase 4（使用 MinIO presigned URL 流程）
- **D-14:** 角色权限：简单角色检查（通过 role 字段区分，后端路由使用装饰器检查权限）
- **D-15:** 公开资料：包含统计（display_name, avatar_url, 胶囊创建数/解锁数/收藏数）

### API设计
- **D-16:** API 文档：Swagger 自动文档（FastAPI 自动生成 `/docs`）
- **D-17:** 错误响应：统一格式 `{detail, code, field?}`，HTTPException 抛出

### Claude's Discretion
- 验证码有效期：5 分钟
- 用户统计：缓存字段（User 表添加 capsules_created、capsules_unlocked、capsules_collected 字段，定时任务或事件更新）
- API Schema 分离：UserSchema（公开）和 UserPrivateSchema（私有）

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 项目规范
- `.planning/PROJECT.md` — 项目愿景、技术栈、约束条件
- `.planning/REQUIREMENTS.md` — 需求列表，追踪到各阶段
- `.planning/ROADMAP.md` — Phase 2 Success Criteria 定义

### 外部参考
- SRS 文档：`G10-码到成功队-时光胶囊-SRS.md` — 原始需求规格，可参考但不完全遵守

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `app/models/user.py` — User 模型已定义，可直接用于认证
- `app/database.py` — 异步数据库连接和异步 Session 已配置
- `app/config.py` — Settings 配置，包含 SECRET_KEY
- `app/api/v1/router.py` — API 路由注册入口

### Established Patterns
- 分层架构：`app/api/`（路由）、`app/models/`（数据模型）、`app/schemas/`（Pydantic 模型）、`app/services/`（业务逻辑）
- 异步数据库： AsyncSession + async_sessionmaker + create_async_engine

### Integration Points
- 认证 API 将挂载 `app/api/v1/auth/`（新建）
- 用户资料 API 将挂载 `app/api/v1/users/`（新建）
- 角色检查装饰器：可在 `app/api/deps/auth.py` 创建

</code_context>

<specifics>
## Specific Ideas

- 邮箱验证码体验简洁；手机号注册流程一步完成
- JWT 存储使用 HttpOnly Cookie 提升安全性

</specifics>

<deferred>
## Deferred Ideas

- **管理后台框架** — Phase 8 实现
- **社交功能（好友系统）** — Phase 7 实现

</deferred>

---

*Phase: 02-auth-identity*
*Context gathered: 2026-04-13*