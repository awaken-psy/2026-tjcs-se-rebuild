# 时光胶囊·校园 (Campus Time Capsule)

## What This Is

一款基于地理位置与时间触发机制的校园数字记忆移动应用。用户可在校园内特定地点创建"时光胶囊"（含文字、图片等多媒体内容），并为其设置时间触发或地点触发解锁条件，让记忆在未来某个时刻或地点被重新发现。目标用户为在校学生、应届毕业生和往届校友，旨在构建跨届学生间的情感连接与校园文化传承。

## Core Value

用户能在校园地图上创建一颗胶囊，设定解锁条件，并在条件满足时打开它看到里面的内容——这个"埋下→等待→开启"的完整体验循环必须流畅、可靠。

## Requirements

### Validated

**Phase 01: Foundation** — 基础架构搭建完成 (v1.0)
- [x] Docker Compose 开发环境配置
- [x] PostgreSQL + PostGIS 数据库初始化
- [x] FastAPI 项目骨架与 Swagger 文档
- [x] GitHub Actions CI/CD 流水线

**Phase 02: Auth & Identity** — 认证系统完成 (v1.0)
- [x] 用户可用邮箱/密码注册与登录
- [x] JWT 认证与会话保持
- [x] 区分普通用户和管理员角色
- [x] 电话/SMS码注册与登录
- [x] 会话管理与登出
- [x] 密码重置功能
- [x] 账户锁定机制
- [x] 用户资料查看与编辑
- [x] 头像上传功能

**Phase 03: Capsule Core** — 胶囊核心功能完成 (v1.0)
- [x] 用户可在当前 GPS 位置创建时光胶囊
- [x] 胶囊内容支持文字和标签
- [x] 用户可设置胶囊标题
- [x] 用户可设置胶囊可见性（私有 / 好友可见 / 校园公开）
- [x] 用户可设置解锁条件（时间触发 / 地点触发 / 无条件）
- [x] 支持草稿保存与二次编辑
- [x] 胶囊编辑（解锁前可编辑所有字段）
- [x] 胶囊软删除（30天保留期）
- [x] 访问统计追踪（查看、点赞、解锁计数）
- [x] 地理围栏半径设置（最小100米）

**Phase 04: Media Upload** — 媒体上传完成 (v1.0)
- [x] 胶囊内容支持图片上传（最多9张，JPEG/PNG）
- [x] MinIO 对象存储集成（presigned URL 流程）
- [x] 图片速率限制（20次/分钟）
- [x] 孤儿媒体清理任务（每日凌晨3点）
- [x] 用户头像上传与显示

**Phase 05: Unlock & Push** — 解锁与推送完成 (v1.0)
- [x] 时间触发：到达指定日期后自动解锁
- [x] 地点触发：用户进入设定地理围栏半径后解锁
- [x] 已解锁胶囊可查看完整内容
- [x] 支持收藏功能
- [x] 推送通知通过JPush路由
- [x] 时间触发解锁自动推送
- [x] 地点触发解锁自动推送
- [x] 核心循环无需推送也能工作

**Phase 06: Map & Discovery** — 地图与发现完成 (v1.0)
- [x] 校园地图展示附近公开胶囊
- [x] 地图图钉显示胶囊摘要
- [x] 时间轴视图浏览自己的胶囊
- [x] 校园胶囊热力图展示
- [x] 按标签和状态过滤胶囊

**Phase 07: Social & Friends** — 社交与好友完成 (v1.0)
- [x] 用户可对公开胶囊进行点赞
- [x] 用户可对公开胶囊发表评论
- [x] 用户可收藏胶囊
- [x] 用户可举报违规胶囊
- [x] 好友可见胶囊仅好友可见（地图和列表）
- [x] 好友可见胶囊媒体访问（部分实现）

**Phase 08: Admin Dashboard** — 管理后台部分完成 (v1.0)
- [x] 管理员日志模型与架构
- [x] 用户举报处理API
- [x] 用户管理API（封禁/解封）

### Active

**管理后台（未完成）**
- [ ] 管理员可审核待发布的公开胶囊
- [ ] 管理员可查看系统数据统计
- [ ] 管理员可查看审核操作日志

**好友功能（未完整）**
- [ ] 用户可发送好友请求
- [ ] 用户可接受/拒绝好友请求
- [ ] 用户可查看好友列表
- [ ] 用户可移除好友
- [ ] 好友可查看好友可见胶囊的图片（FRND-01）

### Out of Scope

- 实时社交聊天功能 — SRS 明确排除，偏离产品定位
- 电商/支付功能 — SRS 明确排除
- 与教务系统/SSO 深度集成 — 列为二期，当前大作业阶段不涉及
- 音频内容支持 — 增加存储和处理复杂度，优先保证图文体验
- 校园导航/路径规划 — SRS 明确排除
- 国际化/多语言 — 大作业阶段无必要，默认中文
- 视频内容 — 存储成本高，暂不支持

## Context

- **背景**：软件工程课程大作业，团队名"码到成功队"（G10），7人团队，实际由1人主导开发
- **交付时间**：2026年6月前
- **SRS 文档**：`G10-码到成功队-时光胶囊-SRS.md`，可作参考但不完全遵守
- **目标平台**：移动端为主（Android + iOS），管理后台为 Web 端
- **校园范围**：系统功能基于地理围栏，仅在校园范围内触发地点解锁

## Development Environment

### 技术栈

**前端：**
- React Native + Expo Router
- TypeScript
- Zustand（状态管理）
- React Native Paper（UI 组件）
- 高德地图 SDK（react-native-amap3d）
- Axios（HTTP 客户端）

**后端：**
- FastAPI（Python Web 框架）
- PostgreSQL + PostGIS（地理空间数据库）
- MinIO（对象存储）
- Docker Compose（开发环境）

### 启动服务

**后端：**
```bash
cd backend
docker-compose up
```

**前端（带日志）：**
```bash
cd frontend
npm run start:log
```

### 日志系统

**前端日志：**
- 位置：`frontend/logs/app-YYYY-MM-DD-HH-mm-ss.log`
- 自动记录所有 API 请求/响应
- 应用内有 🐛 调试按钮可查看和导出日志

**后端日志：**
- 位置：`backend/logs/app.log`
- Docker 日志：`docker-compose logs -f backend`

**日志管理：**
```bash
npm run clean:logs  # 清理7天前的前端日志
```

### 重要说明

**必须使用开发客户端：**
- 项目使用了高德地图（react-native-amap3d）
- 不支持 Expo Go，必须用开发客户端
- 启动命令已包含 `--dev-client` 参数

## Current State (v1.0 Milestone Complete)

- **代码量**: Backend ~40,800 行 Python, Frontend ~4,700 行 TypeScript
- **开发周期**: 2026-04-12 至 2026-04-16（4天）
- **完成阶段**: 12个阶段，43个计划，85个任务
- **技术栈**: FastAPI + PostgreSQL + PostGIS + MinIO + React Native (Expo) + 高德地图 SDK
- **核心功能**:
  - 完整的用户认证系统（邮箱/手机登录、JWT会话）
  - 胶囊创建与编辑（文字、图片、标签、可见性、解锁条件）
  - 时间与地点双触发解锁机制
  - 高德地图集成（胶囊展示、热力图、地理围栏）
  - 社交功能（点赞、评论、收藏、举报、好友系统）
  - 管理后台（用户管理、举报处理、审核日志）

## Constraints

- **Tech Stack**: React Native (前端移动端) + FastAPI (Python 后端) + PostgreSQL (数据库) — 团队技术选型
- **地图服务**: 高德地图 SDK（React Native 端）+ 高德地图 REST API（后端地理计算）— 国内可用性
- **Timeline**: 2026年6月前交付 — 课程截止日期
- **Solo Dev**: 一人开发全栈 — 功能范围需合理规划，优先深度而非广度
- **Performance**: 响应时间 <3s，支持 ≥500 并发 — SRS 要求
- **Security**: HTTPS、bcrypt 密码存储、JWT 认证、PIPL 合规 — SRS 要求
- **Database**: PostgreSQL（支持 PostGIS 地理空间扩展，适合地理围栏计算）
- **Deployment**: Docker 容器化，支持部署到华为云/阿里云

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| React Native 而非 Flutter | 团队/个人更熟悉 JS/TS 生态，社区库更丰富 | ✅ Good - 开发效率高 |
| FastAPI 而非 Spring Boot | 开发速度快，自动生成 API 文档，适合独立开发者 | ✅ Good - API文档自动生成 |
| PostgreSQL + PostGIS | 原生支持地理空间查询，地理围栏计算无需额外库 | ✅ Good - ST_DWithin性能优秀 |
| 高德地图 SDK | 国内定位最准确，免费额度够大作业使用 | ✅ Good - 地理围栏准确 |
| 不支持音频 | 减少开发和存储复杂度，聚焦图文胶囊核心体验 | ✅ Good - 聚焦核心体验 |
| MinIO 对象存储 | 自托管，降低存储成本，便于本地开发 | ✅ Good - 开发体验好 |
| JPush 推送服务 | 国内推送稳定性好，免费额度够用 | ✅ Good - 到达率高 |
| Presigned URL 上传 | 服务端不处理图片字节，减轻带宽和存储压力 | ✅ Good - 扩展性好 |

## Current Milestone: v1.5 测试验证

**目标:** 对v1.0已完成的所有功能进行全面的可行性测试，确保每个功能正常工作

**测试范围:**
- **Phase 09**: 后端API测试 - 55个测试用例，57个API端点
- **Phase 10**: 前端UI测试 - 31个测试用例，8个主要模块
- **总计**: 86个测试用例

**测试文档:** `.planning/TESTING-v1.5.md`

**关键目标:**
- [x] 完成后端API测试 (55/55 通过，100%)
- [ ] 完成前端UI测试 (0/31 完成，0%)
- [ ] 修复发现的bug
- [ ] 确保核心功能100%可用
- [ ] 不引入新功能，仅验证现有功能

**测试进度:**
- Phase 09 (后端API): ✅ 已完成 - 所有55个测试用例通过，未发现阻塞性问题
- Phase 10 (前端UI): 🔄 进行中 - 31个测试用例待执行

## Next Milestone Goals (after v1.5)

- **完成 Phase 8**: 统计仪表盘和审核队列UI
- **修复 FRND-01**: 好友可见胶囊的媒体访问控制
- **401错误处理**: 未认证时自动跳转登录页
- **优化用户体验**: 前端交互细节和错误提示
- **性能优化**: 数据库查询优化和缓存策略

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-04-16 after v1.0 milestone completion*
