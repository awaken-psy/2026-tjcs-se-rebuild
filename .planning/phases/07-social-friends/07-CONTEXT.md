# Phase 7: Social & Friends - Context

**Gathered:** 2026-04-15
**Status:** Ready for planning

<domain>
## Phase Boundary

实现社交互动与好友系统，包括：
- 点赞、评论、收藏、举报 API 与前端交互
- 好友请求发送、接受、拒绝、列表管理
- 好友可见胶囊的访问控制
- 胶囊可见性修改功能

**不包含：**
- 实时聊天（Out of Scope）
- 群组功能（Out of Scope）
- 管理后台审核功能（Phase 8）

</domain>

<decisions>
## Implementation Decisions

### 社交互动 UI 设计
- **D-01:** 互动按钮（点赞、评论、收藏）位于胶囊详情页内，不在地图或 Bottom Sheet 显示
- **D-02:** 评论支持嵌套回复（数据库已有 parent_id 字段支持）
- **D-03:** 评论列表支持时间倒序和热度（点赞数）两种排序方式
- **D-04:** 点赞仅显示数量，不显示点赞用户列表（保护隐私）
- **D-05:** 举报需选择预设原因 + 可选自由文本补充（"其他"选项）
- **D-06:** 预设举报原因：垃圾广告、虚假信息、不当内容、侵权内容、其他
- **D-07:** 用户可查看自己举报的处理状态（待处理/已驳回/已处理）
- **D-08:** 允许同一用户对同一胶囊多次举报（如问题持续）
- **D-09:** 举报被处理后推送通知举报者处理结果
- **D-10:** 评论不允许删除（保持对话完整性）
- **D-11:** 创建者可以点赞、评论、收藏自己的胶囊

### 好友系统设计
- **D-12:** 好友关系为双向确认（A 和 B 互相是好友）
- **D-13:** 添加好友入口：搜索用户昵称、胶囊详情页创建者头像、用户主页
- **D-14:** 收到好友请求时：推送通知 + 应用内通知
- **D-15:** 好友列表和请求入口为独立底部导航 Tab（Friends Tab）
- **D-16:** 好友请求 7 天后自动过期
- **D-17:** 好友请求被拒绝后允许再次发送（无冷却期）
- **D-18:** 删除好友时静默删除，不通知对方
- **D-19:** 删除好友后，对方已收藏的好友胶囊仍可访问
- **D-20:** 无好友数量上限
- **D-21:** 好友请求列表分页显示，每页 20 条

### 可见性控制逻辑
- **D-22:** 好友可见胶囊在地图上默认显示为半透明图钉（与公开胶囊区分）
- **D-23:** 允许将胶囊可见性从 public/friends 改为 private
- **D-24:** 改为 private 后，已收藏用户仍可访问该胶囊
- **D-25:** 好友胶囊需满足解锁条件才能查看内容（与公开胶囊一致）
- **D-26:** 可见性控制适用于所有场景：地图、时间轴、详情页、列表
- **D-27:** 任何用户都可以评论公开已解锁胶囊（非仅好友）

### Claude's Discretion
- 好友请求过期的清理任务实现方式
- 点赞数统计的缓存策略
- 好友胶囊图钉的透明度数值（UI 细节）

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 数据模型
- `backend/app/models/like.py` — Like 模型已存在
- `backend/app/models/comment.py` — Comment 模型已存在（支持 parent_id 嵌套）
- `backend/app/models/report.py` — Report 模型已存在（含 status 枚举）
- `backend/app/models/bookmark.py` — Bookmark 模型已存在
- `backend/app/models/capsule.py` — Visibility 枚举已包含 friends 选项
- `backend/app/models/user.py` — User 模型（需添加 friendships 关系）

### 已实现 API
- `backend/app/api/v1/bookmarks.py` — 收藏 API 已完成（创建、删除、列表、检查）
- `backend/app/api/v1/router.py` — 路由注册位置

### 需求规格
- `.planning/REQUIREMENTS.md` §SOCL-01~08, FRND-01~03 — Phase 7 需求定义

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **Like Model**: 已有完整模型定义，仅需创建 API 端点
- **Comment Model**: 已有 parent_id 支持嵌套回复，仅需创建 API 端点
- **Report Model**: 已有 status 枚举（pending/reviewed/resolved），仅需创建 API 端点
- **Bookmark API**: 完整实现可作为 Like/Comment/Report API 参考
- **Visibility Enum**: 已包含 private/friends/public 三种状态

### Established Patterns
- **API 端点模式**: 参考 bookmarks.py — CRUD + 分页 + 认证依赖
- **认证**: `get_current_user` 依赖注入
- **分页**: page/page_size 参数 + offset/limit + total count
- **错误响应**: `{"detail": "...", "code": "..."}` 格式

### Integration Points
- **路由注册**: `backend/app/api/v1/router.py` 添加新路由
- **数据库迁移**: 需创建 friendships 表
- **前端导航**: `frontend/app/(tabs)/_layout.tsx` 添加 Friends Tab
- **地图图钉**: `frontend/app/(tabs)/index.tsx` 需区分好友胶囊显示样式

### Missing Components
- **Friendship Model**: 需新建模型（requester_id, accepter_id, status, created_at）
- **Like API**: 需创建（创建/取消点赞、点赞列表）
- **Comment API**: 需创建（创建评论、评论列表、排序）
- **Report API**: 需创建（创建举报、我的举报列表）
- **Friendship API**: 需创建（发送/接受/拒绝请求、好友列表、删除好友）
- **好友可见性过滤**: 需在 capsules.py 和 map.py 中添加好友关系判断

</code_context>

<specifics>
## Specific Ideas

- 好友胶囊在地图上使用半透明图钉，视觉上与公开胶囊区分
- 好友 Tab 使用用户图标或双人图标
- 举报预设原因使用 Radio 选择器，"其他"选项展开文本输入框
- 好友请求卡片显示用户头像、昵称、发送时间

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 07-social-friends*
*Context gathered: 2026-04-15*
