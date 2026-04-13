# 时光胶囊·校园 (Campus Time Capsule)

## What This Is

一款基于地理位置与时间触发机制的校园数字记忆移动应用。用户可在校园内特定地点创建"时光胶囊"（含文字、图片等多媒体内容），并为其设置时间触发或地点触发解锁条件，让记忆在未来某个时刻或地点被重新发现。目标用户为在校学生、应届毕业生和往届校友，旨在构建跨届学生间的情感连接与校园文化传承。

## Core Value

用户能在校园地图上创建一颗胶囊，设定解锁条件，并在条件满足时打开它看到里面的内容——这个"埋下→等待→开启"的完整体验循环必须流畅、可靠。

## Requirements

### Validated

**Phase 01: Foundation** — 基础架构搭建完成
- [x] Docker Compose 开发环境配置
- [x] PostgreSQL + PostGIS 数据库初始化
- [x] FastAPI 项目骨架与 Swagger 文档
- [x] GitHub Actions CI/CD 流水线

**Phase 02: Auth & Identity** — 认证系统完成
- [x] 用户可用邮箱/密码注册与登录
- [x] JWT 认证与会话保持
- [x] 区分普通用户和管理员角色

**Phase 03: Capsule Core** — 胶囊核心功能完成
- [x] 用户可在当前 GPS 位置创建时光胶囊
- [x] 胶囊内容支持文字（图片延后 Phase 4）
- [x] 用户可设置胶囊标题、标签
- [x] 用户可设置胶囊可见性（私有 / 好友可见 / 校园公开）
- [x] 用户可设置解锁条件（时间触发 / 地点触发 / 无条件）
- [x] 支持草稿保存与二次编辑
- [x] 胶囊编辑（解锁前可编辑所有字段）
- [x] 胶囊软删除（30天保留期）
- [x] 访问统计追踪（查看、点赞、解锁计数）

**Phase 04: Media Upload** — 媒体上传完成
- [x] 用户可上传头像
- [x] 胶囊内容支持图片上传（最多9张，JPEG/PNG）
- [x] MinIO 对象存储集成（presigned URL 流程）
- [x] 图片速率限制（20次/分钟）
- [x] 孤儿媒体清理任务（每日凌晨3点）

### Active

**用户资料**
- [ ] 用户可查看和编辑个人资料（头像已完成，显示名称延后）

**胶囊解锁与浏览**
- [ ] 时间触发：到达指定日期后自动解锁
- [ ] 地点触发：用户进入设定地理围栏半径后解锁（基于高德地图 SDK）
- [ ] 已解锁胶囊可查看完整内容
- [ ] 支持时间轴视图浏览自己的胶囊
- [ ] 支持地图视图浏览附近的公开胶囊

**社交互动**
- [ ] 用户可对公开胶囊进行点赞
- [ ] 用户可对公开胶囊发表评论
- [ ] 用户可收藏胶囊
- [ ] 用户可举报违规胶囊

**管理后台**
- [ ] 管理员可审核待发布的公开胶囊
- [ ] 管理员可处理用户举报
- [ ] 管理员可查看用户列表与封禁用户
- [ ] 管理员可查看系统数据统计（胶囊数、用户数、活跃度）

**可视化扩展**
- [ ] 校园胶囊热力图（展示记忆的空间分布）
- [ ] 时间轴可视化展示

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
| React Native 而非 Flutter | 团队/个人更熟悉 JS/TS 生态，社区库更丰富 | — Pending |
| FastAPI 而非 Spring Boot | 开发速度快，自动生成 API 文档，适合独立开发者 | — Pending |
| PostgreSQL + PostGIS | 原生支持地理空间查询，地理围栏计算无需额外库 | — Pending |
| 高德地图 SDK | 国内定位最准确，免费额度够大作业使用 | — Pending |
| 不支持音频 | 减少开发和存储复杂度，聚焦图文胶囊核心体验 | — Pending |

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
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-04-14 after Phase 04 completion*
