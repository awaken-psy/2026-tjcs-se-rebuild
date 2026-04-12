# Phase 2: Auth & Identity - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-13
**Phase:** 02-auth-identity
**Areas discussed:** 认证方式与会话管理, 用户资料与角色, API设计

---

## 认证方式与流程

| Option | Description | Selected |
|--------|-------------|----------|
| 邮箱/手机分开处理 | 邮箱注册一步完成，发送验证邮件；手机注册需短信验证码确认 | ✓ |
| 统一注册流程 | 允许同时填写邮箱和手机，用户可选绑定哪些 | |
| 仅邮箱注册 | 只支持邮箱注册，手机号作为可选绑定项后续添加 | |

**User's choice:** 邮箱/手机分开处理
**Notes:** 邮箱必填，手机可选

---

## 会话管理与安全
| Option | Description | Selected |
|--------|-------------|----------|
| HttpOnly Cookie | 后端设置 httpOnly cookie，前端无需手动存储，防 XSS 攻击 | ✓ |
| 客户端 SecureStore | 前端自行存储在 SecureStore，需要在请求头手动添加 Authorization | |
| 混合存储 | Access Token 用 cookie，Refresh Token 用 SecureStore | |

**User's choice:** HttpOnly Cookie
**Notes:** SRS 强调安全性，httpOnly Cookie 防止 XSS 攻击

---

## Token过期策略
| Option | Description | Selected |
|--------|-------------|----------|
| 短期 + 长期 | Access Token 15分钟，Refresh Token 7天 | |
| 中期 + 超长期 | Access Token 1小时，Refresh Token 30天 | ✓ |
| 长期 + 极长期 | Access Token 24小时，Refresh Token 90天 | |

**User's choice:** 中期 + 超长期
**Notes:** Access Token 1小时，Refresh Token 30天

---

## Token刷新机制
| Option | Description | Selected |
|--------|-------------|----------|
| 轮换刷新 | 每次刷新返回新 Access Token 和新 Refresh Token，旧 Token 立即失效 | ✓ |
| 简单刷新 | 只返回新 Access Token，Refresh Token 保持不变 | |
| 一次性 Refresh | 刷新时不返回 Refresh Token，只在登录时生成 | |

**User's choice:** 轮换刷新
**Notes:** 安全最佳实践

---

## 登录限制
| Option | Description | Selected |
|--------|-------------|----------|
| 账户锁定 | 记录失败次数，5次失败后锁定账户15分钟 | ✓ |
| IP 限流 | IP 维度限制，同一 IP 10次/分钟 | |
| 无限制 | 不限制，仅记录日志 | |

**User's choice:** 账户锁定
**Notes:** 防止暴力破解

---

## 登出机制
| Option | Description | Selected |
|--------|-------------|----------|
| Token 黑名单 | 后端维护 token 黑名单，登出时将 refresh token 加入黑名单 | ✓ |
| Token Version | 用户表添加 token_version 字段，登出时 +1，所有旧 token 失效 | |
| 仅清除 Cookie | 登出只清除 cookie，不处理后端状态 | |

**User's choice:** Token 黑名单
**Notes:** JWT 本身无法撤销，需要后端机制

---

## 密码重置
| Option | Description | Selected |
|--------|-------------|----------|
| 邮箱重置链接 | 发送包含 JWT 的重置链接到邮箱，链接 5 分钟有效 | ✓ |
| 邮箱验证码 | 发送 6 位数字验证码到邮箱，验证后设置新密码 | |
| 短信验证码 | 通过绑定的手机号发送短信验证码重置 | |

**User's choice:** 邮箱重置链接
**Notes:** REQUIREMENTS 提到"通过邮箱链接重置密码"

---

## 多设备登录
| Option | Description | Selected |
|--------|-------------|----------|
| 允许多设备 | 不限制设备数量，每个设备独立 token | ✓ |
| 单设备登录 | 仅允许一个设备登录，新登录踢掉旧设备 | |
| 限制设备数 | 最多 3 个设备同时登录 | |

**User's choice:** 允许多设备
**Notes:** 每个设备独立 token

---

## 用户资料与角色
### 资料字段
| Option | Description | Selected |
|--------|-------------|----------|
| 扩展资料 | 允许设置 bio（个人简介）和个性化字段 | ✓ |
| 基础资料 | 只有 display_name 和 avatar_url 可编辑 | |
| 完全自定义 | 允许自定义多个用户资料字段 | |

**User's choice:** 扩展资料
**Notes:** 需要数据库迁移添加 bio 字段

---

### 头像上传
| Option | Description | Selected |
|--------|-------------|----------|
| 延后到 Phase 4 | 使用 MinIO presigned URL 上传 | ✓ |
| 现在实现 | 复用 Phase 1 的 MinIO 配置 | |
| 仅外部链接 | 只支持外部头像链接，不提供上传 | |

**User's choice:** 延后到 Phase 4
**Notes:** Phase 4 专门处理媒体上传

---

### 角色权限
| Option | Description | Selected |
|--------|-------------|----------|
| 简单角色检查 | 通过 role 字段区分，后端路由使用装饰器检查权限 | ✓ |
| RBAC 权限系统 | 数据库存储细粒度权限，支持动态分配 | |
| 最小权限 | 仅区分登录/未登录，管理员功能硬编码 | |

**User's choice:** 简单角色检查
**Notes:** 数据库已有 role枚举（user/admin）

---

### 公开资料
| Option | Description | Selected |
|--------|-------------|----------|
| 包含统计 | 公开 display_name, avatar_url、胶囊统计（创建数、解锁数、收藏数） | ✓ |
| 基础公开 | 仅 display_name 和 avatar_url 公开可见 | |
| 用户控制 | 用户可选择公开哪些信息 | |

**User's choice:** 包含统计
**Notes:** PROF-03 要求查看其他用户的公开资料

---

## API设计
### API文档
| Option | Description | Selected |
|--------|-------------|----------|
| Swagger 自动文档 | FastAPI 自动生成的 Swagger 文档，无需额外工作 | ✓ |
| ReDoc 文档 | 使用 ReDoc 或其他工具生成更友好的文档 | |
| 手动文档 | 手写 Markdown API 文档 | |

**User's choice:** Swagger 自动文档
**Notes:** FastAPI 自动生成

---

### 错误响应
| Option | Description | Selected |
|--------|-------------|----------|
| 统一格式 | 统一错误响应格式 {detail, code, field?}，HTTPException 抛出 | ✓ |
| 默认格式 | 直接返回 FastAPI 默认错误格式 | |
| 详细错误码 | 为每种错误定义详细的错误码和消息 | |

**User's choice:** 统一格式
**Notes:** HTTPException 抛出

---

## Claude's Discretion
- 验证码有效期：5 分钟
- 用户统计：缓存字段（User 表添加 capsules_created、capsules_unlocked、capsules_collected 字段，定时任务或事件更新）
- API Schema 分离：UserSchema（公开）和 UserPrivateSchema（私有）

---

## Deferred Ideas
(未讨论期间提及的功能，已记录待后续阶段)

---

*Phase: 02-auth-identity*
*Discussion log: 2026-04-13*