# Phase 5: Unlock & Push - Context

**Gathered:** 2026-04-14
**Status:** Ready for planning

<domain>
## Phase Boundary

实现胶囊的时间触发和地点触发解锁,并通过推送通知用户——核心情感循环"埋下→等待→开启"完整工作。包含:
- 时间触发解锁(APScheduler cron 每分钟检查)
- 地点触发解锁(前端持续位置监听,后端 ST_DWithin 验证)
- 推送通知(JPush,开发阶段 Mock)
- 收藏功能(精简版,为解锁通知服务)
- 已解锁胶囊完整内容查看
- 附近可解锁胶囊列表

**不包含:** 地图展示(Phase 6)、社交互动(Phase 7 评论/点赞/好友)、管理审核(Phase 8)

</domain>

<decisions>
## Implementation Decisions

### 推送通知服务
- **D-01:** 开发阶段使用 Mock JPush(与短信服务模式一致),生产环境对接 JPush API
- **D-02:** JPush 配置添加到 `app/config.py`(JPUSH_APP_KEY, JPUSH_MASTER_SECRET, PUSH_PROVIDER)
- **D-03:** 推送服务层设计:PushService 抽象接口 + MockPushService + JPushService 实现

### 时间触发解锁
- **D-04:** 使用现有 APScheduler(已在 main.py 运行),添加每分钟 cron 任务检查 unlock_at
- **D-05:** 批量处理:一次查询所有 `status=published AND unlock_type='time' AND unlock_at <= now()` 的胶囊
- **D-06:** 过去时间的胶囊(创建时已过期)也在下次 cron 运行时立即解锁
- **D-07:** 解锁时批量更新 status → unlocked,并触发推送通知

### 地点触发解锁
- **D-08:** 前端持续位置监听,定时批量上报(每30秒一次)
- **D-09:** 后端 checkin API 接收用户 GPS 坐标(GCJ-02),使用 ST_DWithin 查询附近 capsule
- **D-10:** 限流:同一用户30秒内最多上报一次位置
- **D-11:** 进入围栏后预览仅显示标题+标签,用户点击"打开胶囊"后才正式解锁并显示完整内容
- **D-12:** unlock_type="none" 的胶囊同样需要用户点击"打开"才显示完整内容(流程一致)
- **D-13:** 用户同时进入多个围栏时,返回可解锁胶囊列表,用户逐个点击打开

### 收藏功能(精简版)
- **D-14:** Phase 5 实现精简收藏 API:收藏(POST)和取消收藏(DELETE)
- **D-15:** 收藏功能仅为解锁通知服务,评论、点赞等社交功能延后 Phase 7
- **D-16:** 需要新建 Bookmark 模型(user_id, capsule_id, created_at)和对应的数据库迁移
- **D-17:** 解锁推送同时发给创建者和所有收藏者

### 推送通知行为
- **D-18:** 解锁时立即推送通知(不延迟)
- **D-19:** 推送内容:标题 + 提示语("你埋下的时光胶囊解锁了"或"你收藏的时光胶囊解锁了")
- **D-20:** 推送失败时仅记录日志,不重试;App 前台时用户主动拉取解锁列表(PUSH-04 兜底)
- **D-21:** 核心解锁循环不依赖推送——App 前台时主动检查解锁状态并展示

### 附近可解锁胶囊
- **D-22:** "附近"定义:用户位置周边1km范围
- **D-23:** 返回条件:status=published, unlock_type=time 且 unlock_at <= now, 或 unlock_type=location/none 且用户在围栏内
- **D-24:** 预览信息:仅标题+标签(保护内容隐私,保留惊喜感)

### 设备 Token 管理
- **D-25:** 用户登录时注册设备 token,支持多设备(一台用户可有多个 token)
- **D-26:** DeviceToken 模型已存在,可直接使用
- **D-27:** 登出时不删除 token(允许跨设备推送),token 去重由 UniqueConstraint 保证

### Claude's Discretion
- 收藏 API 的分页和排序策略
- JPush API 调用的具体错误码处理
- 位置上报 API 的坐标精度处理
- 推送消息的本地化文案(默认中文)

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 项目规范
- `.planning/PROJECT.md` — 项目愿景、技术栈、约束条件
- `.planning/REQUIREMENTS.md` — 需求列表,UNLK-01 ~ UNLK-05, PUSH-01 ~ PUSH-04 映射到此阶段
- `.planning/ROADMAP.md` — Phase 5 Success Criteria 定义

### 先前阶段上下文
- `.planning/phases/03-capsule-core/03-CONTEXT.md` — 胶囊状态机(published → unlocked),解锁条件定义
- `.planning/phases/02-auth-identity/02-CONTEXT.md` — 认证与权限,get_current_user

### 代码参考
- `backend/app/main.py` — APScheduler 已配置(每日清理),可参考添加定时解锁任务
- `backend/app/models/capsule.py` — Capsule 模型,包含 unlock_type, unlock_at, geofence_radius, location, status
- `backend/app/models/device_token.py` — DeviceToken 模型,包含 user_id, token, platform
- `backend/app/services/cleanup.py` — 定时任务实现模式(可参考)
- `backend/app/services/sms.py` — Mock + 生产双实现模式(可参考 JPush 实现)
- `backend/app/config.py` — 配置管理,需添加 JPush 配置

### 外部参考
- SRS 文档:`G10-码到成功队-时光胶囊-SRS.md` — 原始需求规格,可参考但不完全遵守

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/app/main.py` — APScheduler AsyncIOScheduler 已初始化,可直接添加新任务
- `backend/app/models/device_token.py` — DeviceToken 模型已就绪(user_id, token, platform, UniqueConstraint)
- `backend/app/models/capsule.py` — Capsule 模型包含所有解锁所需字段
- `backend/app/services/sms.py` — Mock + 生产双实现模式,SmsService 抽象可参考
- `backend/app/config.py` — Settings 模式,可扩展 JPush 配置
- `backend/app/api/deps/auth.py` — get_current_user 依赖

### Established Patterns
- 分层架构:`app/api/`(路由)、`app/models/`(数据模型)、`app/schemas/`(Pydantic)、`app/services/`(业务逻辑)
- Mock + 生产双实现:SMS 服务使用 `SMS_PROVIDER` 环境变量切换,push 服务可复用此模式
- 异步数据库操作:AsyncSession + await
- 认证保护路由:`Depends(get_current_user)`
- 错误响应:统一格式 `{detail, code, field?}`

### Integration Points
- 解锁 API 将挂载 `app/api/v1/capsules/`(扩展现有路由)或新建 `app/api/v1/unlock.py`
- 收藏 API 将挂载 `app/api/v1/bookmarks.py`(新建)
- 推送服务将创建 `app/services/push.py`(新建)
- 定时解锁任务将在 `app/main.py` lifespan 中注册
- checkin/位置上报 API 将新建 `app/api/v1/checkin.py`
- 需要 Alembic 迁移创建 bookmarks 表

</code_context>

<specifics>
## Specific Ideas

- 收藏者也能收到解锁推送——核心情感循环的重要部分,让朋友们可以一起等待、一起收到惊喜
- 地点解锁采用"预览 + 点击打开"模式,进入围栏先看到标题+标签,点击后才正式解锁——保留惊喜感
- 推送内容简洁(标题+提示语),不在通知栏泄露完整内容
- 即使推送失败,App 前台也能通过主动拉取获取解锁状态——核心循环不依赖推送

</specifics>

<deferred>
## Deferred Ideas

- **完整社交功能(评论、点赞、好友)** — Phase 7 实现
- **地图展示(胶囊 pins、热力图)** — Phase 6 实现
- **推送重试机制** — 当前仅记录日志,如果需要可在后续迭代中添加持久化队列

---

*Phase: 05-unlock-push*
*Context gathered: 2026-04-14*
