# Phase 5: Unlock & Push - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-14
**Phase:** 05-unlock-push
**Areas discussed:** 推送服务, 定时解锁, 地点触发, 位置上报, 解锁流程, 推送时机, Follow机制, 附近范围, 收藏功能, 推送失败, 预览内容, Unlock type=none, 多重围栏, 推送内容, Device Token

---

## 推送服务

| Option | Description | Selected |
|--------|-------------|----------|
| Mock + 生产 JPush (推荐) | 开发阶段使用固定响应,生产环境对接 JPush API | ✓ |
| 直接集成 JPush | 需要账号和 AppKey,调试更真实但配置复杂 | |
| Firebase FCM | 国际化更好但国内 OEM 渠道支持不如 JPush | |

**User's choice:** Mock + 生产 JPush (推荐)
**Notes:** 与短信服务模式一致,开发阶段安全且便于测试

---

## 定时解锁频率

| Option | Description | Selected |
|--------|-------------|----------|
| Cron 每分钟检查 (推荐) | 及时性好,负载可控 | ✓ |
| 每5分钟检查 | 减少查询但用户可能等待最多5分钟 | |
| 动态任务调度 | 精确解锁但管理复杂 | |

**User's choice:** Cron 每分钟检查 (推荐)

---

## 地点触发时机

| Option | Description | Selected |
|--------|-------------|----------|
| 仅 App 前景时检查in (推荐) | 简单清晰,用户打开 App 时检查 | |
| 持续位置监听 | 更及时但耗电 | ✓ |
| 手动触发 | 用户点击按钮触发,最省电但体验稍差 | |

**User's choice:** 持续位置监听
**Notes:** 用户选择持续监听模式,但配合30秒上报频率和批量上报策略

---

## 位置上报策略

| Option | Description | Selected |
|--------|-------------|----------|
| 定时批量上报 (推荐) | 每30秒上报一次,后端返回附近可解锁胶囊列表 | ✓ |
| 距离变化触发 | 移动超过一定距离才上报,流量更少 | |
| 仅手动检查 | 不上报,用户体验差 | |

**User's choice:** 定时批量上报 (推荐)

---

## 位置上报频率

| Option | Description | Selected |
|--------|-------------|----------|
| 30秒/次 (推荐) | 平衡及时性和服务器压力 | ✓ |
| 10秒/次 | 更频繁,服务器压力更大 | |
| 60秒/次 | 省电但可能错过地理围栏 | |

**User's choice:** 30秒/次 (推荐)

---

## 解锁流程(地点触发)

| Option | Description | Selected |
|--------|-------------|----------|
| 自动解锁 (推荐) | 进入围栏自动解锁显示完整内容 | |
| 手动打开 | 收到通知后点击打开才解锁 | |
| 部分预览解锁 | 围栏内预览部分内容,点击后解锁完整内容 | ✓ |

**User's choice:** 用户自定义(兼具手动和部分预览)
**Notes:** 用户进入围栏后收到通知,点击"打开胶囊"后才解锁,围栏内可预览部分内容(如标题),点击后才解锁完整内容

---

## 推送时机

| Option | Description | Selected |
|--------|-------------|----------|
| 解锁时立即推送 (推荐) | 时间到或位置到达时立即推送 | ✓ |
| 不推送,仅列表更新 | 用户主动检查解锁状态 | |
| 双重通知 | 立即推送 + App内列表更新 | |

**User's choice:** 解锁时立即推送 (推荐)

---

## Follow 机制(收藏者推送)

| Option | Description | Selected |
|--------|-------------|----------|
| 仅创建者 (推荐) | 只推给自己创建的胶囊 | |
| 创建者 + 收藏者 | Phase 5 实现收藏功能 | ✓ |
| 创建者 + 关注者 | 新增关注功能,溢出 Phase 7 | |

**User's choice:** 创建者 + 收藏者
**Notes:** 用户举例说明:和朋友一起创建胶囊,朋友收藏后,10年后解锁时三人同时收到推送——核心情感体验的重要部分

---

## 附近可解锁胶囊范围

| Option | Description | Selected |
|--------|-------------|----------|
| 2km (推荐) | 覆盖校园范围 | |
| 500m | 更窄范围 | |
| 5km | 更广但结果过多 | |

**User's choice:** 1km(用户自定义)
**Notes:** 用户选择1km,适合校园场景

---

## 收藏功能范围

| Option | Description | Selected |
|--------|-------------|----------|
| 精简收藏 API (推荐) | Phase 5 实现简单收藏/取消收藏,为解锁通知服务 | ✓ |
| 延后收藏功能 | 完全延后到 Phase 7 | |

**User's choice:** 精简收藏 API (推荐)

---

## 推送失败处理

| Option | Description | Selected |
|--------|-------------|----------|
| 仅记录日志 (推荐) | 静默记录,不重试,App前台主动拉取兜底 | ✓ |
| 指数重试3次 | 增加复杂度但提高送达率 | |
| 持久化队列 | 最可靠但复杂度最高 | |

**User's choice:** 仅记录日志 (推荐)

---

## 预览内容(地点触发)

| Option | Description | Selected |
|--------|-------------|----------|
| 仅标题+标签 (推荐) | 保留神秘感 | ✓ |
| 标题+标签+创建者 | 用户能知道是谁埋的胶囊 | |
| 完整预览信息 | 可能削弱惊喜感 | |

**User's choice:** 仅标题+标签 (推荐)

---

## unlock_type="none" 处理

| Option | Description | Selected |
|--------|-------------|----------|
| 立即可见 (推荐) | 到达位置后直接显示完整内容 | |
| 需要点击打开 | 与时间/地点触发流程一致 | ✓ |

**User's choice:** 需要点击打开
**Notes:** 保持流程一致性

---

## 多重围栏处理

| Option | Description | Selected |
|--------|-------------|----------|
| 返回列表 (推荐) | 一次返回所有可解锁胶囊,用户逐个打开 | ✓ |
| 逐个推送 | 只返回最近的胶囊 | |

**User's choice:** 返回列表 (推荐)

---

## 推送消息内容

| Option | Description | Selected |
|--------|-------------|----------|
| 标题+提示语 (推荐) | 简洁且保护内容隐私 | ✓ |
| 标题+内容摘要 | 更多信息但可能破坏惊喜 | |

**User's choice:** 标题+提示语 (推荐)

---

## Device Token 管理

| Option | Description | Selected |
|--------|-------------|----------|
| 登录注册,多设备 (推荐) | 支持多设备,登出不删除 | ✓ |
| 登录注册,登出删除 | 确保不推送到已登出设备 | |

**User's choice:** 登录注册,多设备 (推荐)

---

## Claude's Discretion

- 收藏 API 的分页和排序策略
- JPush API 调用的具体错误码处理
- 位置上报 API 的坐标精度处理
- 推送消息的本地化文案

## Deferred Ideas

None — discussion stayed within phase scope