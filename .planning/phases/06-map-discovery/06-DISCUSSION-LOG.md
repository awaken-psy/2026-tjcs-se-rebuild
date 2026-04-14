# Phase 6: Map & Discovery - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-14
**Phase:** 06-map-discovery
**Areas discussed:** 地图 API 设计, 地图交互体验, 时间轴视图, 热力图实现, 前端架构, 后端 API 端点

---

## 地图 API 设计

| Option | Description | Selected |
|--------|-------------|----------|
| 边界框查询 | 后端接收矩形边界（SW/NE 坐标）+ 缩放级别 | ✓ |
| 中心点+半径查询 | 前端传中心点 + 半径 | |
| 中心点+可视范围查询 | 前端传中心点 + 可视范围（宽高像素） | |

**User's choice:** 边界框查询
**Notes:** 后端接收矩形边界（SW/NE 坐标），前端拖拽/缩放时请求新边界

| Option | Description | Selected |
|--------|-------------|----------|
| 后端聚合+定时预计算 | 后端按网格聚合，定时预计算密度数据 | ✓ |
| 后端全量坐标+前端渲染 | 后端返回所有坐标，前端 HeatMap 插件渲染 | |
| 后端实时聚合 | 每次请求动态计算 | |

**User's choice:** 后端聚合+定时预计算
**Notes:** 数据在后台定时预计算

| Option | Description | Selected |
|--------|-------------|----------|
| 高德 React Native SDK | 原生渲染，性能好 | ✓ |
| 高德 Web JS SDK (WebView) | WebView 内嵌，一次开发两端可用 | |
| 由 Claude 的裁量权决定 | 让研究阶段调研后再决定 | |

**User's choice:** 高德 React Native SDK
**Notes:** 原生渲染，性能更好

---

## 地图交互体验

| Option | Description | Selected |
|--------|-------------|----------|
| 颜色区分 | 蓝色=未解锁，绿色=已解锁 | |
| 形状区分 | 圆形=未解锁，菱形=已解锁 | |
| 大小区分 | 已解锁 Pin 更大 | |
| 由 Claude 的裁量权决定 | 交给 UI 研究阶段 | ✓ |

**User's choice:** 由 Claude 的裁量权决定
**Notes:** Pin 样式交给后续阶段决定

| Option | Description | Selected |
|--------|-------------|----------|
| 底部弹出半屏卡片 | Bottom Sheet 模式 | ✓ |
| Pin 上方气泡 | 轻量但信息有限 | |
| 直接进入详情页 | 全屏展示 | |

**User's choice:** 底部弹出半屏卡片
**Notes:** 移动端常见的 Bottom Sheet 模式

| Option | Description | Selected |
|--------|-------------|----------|
| 顶部筛选栏 | 可展开的筛选栏，不遮挡地图 | ✓ |
| 右上角筛选按钮 | 弹出筛选面板 | |
| 底部导航栏入口 | 与地图导航集成 | |

**User's choice:** 顶部筛选栏
**Notes:** 始终可见，不遮挡地图

---

## 时间轴视图

| Option | Description | Selected |
|--------|-------------|----------|
| 垂直时间轴列表 | 左侧时间线 + 右侧卡片 | ✓ |
| 横滑卡片 | 类似 Instagram Story | |
| 普通列表 | 无时间线装饰 | |

**User's choice:** 垂直时间轴列表
**Notes:** 像微信朋友圈那种感觉

| Option | Description | Selected |
|--------|-------------|----------|
| 默认创建时间，可切换 | 用户可切换排序维度 | ✓ |
| 默认解锁时间 | 未解锁胶囊单独一组 | |
| 仅创建时间 | 固定排序 | |

**User's choice:** 默认创建时间，可切换
**Notes:** 用户可在筛选器中切换排序维度

| Option | Description | Selected |
|--------|-------------|----------|
| 标题+标签+时间+状态+预览图 | 信息充足但不拥挤 | ✓ |
| 极简：仅标题+时间 | 适合胶囊数量多 | |
| 信息丰富版 | 包含距离、点赞数等 | |

**User's choice:** 标题+标签+时间+状态+预览图
**Notes:** 信息充足但不拥挤

---

## 热力图实现

| Option | Description | Selected |
|--------|-------------|----------|
| 校园级网格 (~100m) | 适合校园场景 | ✓ |
| 建筑级网格 (~50m) | 更精细但数据量大 | |
| 由 Claude 的裁量权决定 | 让研究阶段决定 | |

**User's choice:** 校园级网格 (~100m)
**Notes:** 100m x 100m 网格

| Option | Description | Selected |
|--------|-------------|----------|
| 手动开关触发 | 地图上"热力图"按钮，不默认开启 | ✓ |
| 默认开启 | 进入地图页自动显示 | |

**User's choice:** 手动开关触发
**Notes:** 不影响普通地图浏览

---

## 前端架构

| Option | Description | Selected |
|--------|-------------|----------|
| Expo | 快速初始化 + 简化配置 | ✓ |
| React Native CLI | 不依赖 Expo | |

**User's choice:** Expo
**Notes:** 适合校园开发场景

| Option | Description | Selected |
|--------|-------------|----------|
| 底部 Tab 导航 | 地图/时间轴/我的/设置并列 | ✓ |
| 侧边抽屉导航 | 适合功能多的情况 | |
| 地图为主入口 | 时间轴为子页面 | |

**User's choice:** 底部 Tab 导航
**Notes:** 符合移动端习惯

| Option | Description | Selected |
|--------|-------------|----------|
| Phase 6 包含前端初始化 | 先搭建前端壳，再做功能 | ✓ |
| 拆分为前置阶段 (5.1) | 单独做前端初始化 | |
| 独立前端初始化任务 | 不插入 roadmap | |

**User's choice:** Phase 6 包含前端初始化
**Notes:** 保持连贯性

| Option | Description | Selected |
|--------|-------------|----------|
| React Native Paper | 成熟稳定 + 主题系统 | ✓ |
| React Native Reusables | 复制粘贴模式 | |
| 由 Claude 的裁量权决定 | 让研究阶段推荐 | |

**User's choice:** React Native Paper
**Notes:** 社区活跃，支持自定义主题

| Option | Description | Selected |
|--------|-------------|----------|
| Zustand | 轻量简洁 + 学习成本低 | ✓ |
| React Context | 原生方案 | |
| Redux Toolkit | 传统但重量 | |

**User's choice:** Zustand
**Notes:** 适合中小型应用

| Option | Description | Selected |
|--------|-------------|----------|
| axios + 拦截器 | 支持自动 JWT | ✓ |
| fetch (原生) | 零依赖 | |
| OpenAPI 代码生成 | 类型安全 | |

**User's choice:** axios + 拦截器
**Notes:** 自动处理 Token 附加和刷新

| Option | Description | Selected |
|--------|-------------|----------|
| expo-secure-store | 安全 + SRS 要求 | ✓ |
| AsyncStorage | 不加密 | |

**User's choice:** expo-secure-store
**Notes:** 使用 iOS Keychain / Android Keystore

| Option | Description | Selected |
|--------|-------------|----------|
| 环境变量配置 | Expo app.json extra 字段 | ✓ |
| 硬编码 | 不安全 | |

**User's choice:** 环境变量配置
**Notes:** 支持开发/生产环境切换

---

## 后端 API 端点

| Option | Description | Selected |
|--------|-------------|----------|
| 新建 map.py 独立路由 | 职责清晰 | ✓ |
| 扩展现有 capsules.py | 文件会变大 | |

**User's choice:** 新建 map.py 独立路由
**Notes:** 职责清晰，不污染现有 capsules.py

| Option | Description | Selected |
|--------|-------------|----------|
| GET /map/capsules (边界框+筛选) | 接收 SW/NE 坐标 | ✓ |
| POST /map/query | 接收中心点+半径 | |

**User's choice:** GET /map/capsules
**Notes:** 查询参数传递边界框

| Option | Description | Selected |
|--------|-------------|----------|
| 扩展 GET /capsules (加 sort_by) | 复用现有端点 | ✓ |
| 新建 GET /timeline | 职责清晰但增加端点 | |

**User's choice:** 扩展 GET /capsules
**Notes:** 简单且足够应对当前需求

| Option | Description | Selected |
|--------|-------------|----------|
| GET /map/heatmap (全局返回) | 整个校园密度数据 | ✓ |
| GET /map/heatmap + 边界参数 | 支持指定区域 | |

**User's choice:** 全局返回
**Notes:** 校园面积有限，全量计算很快

| Option | Description | Selected |
|--------|-------------|----------|
| Token 检查→自动跳转 | 有效→主页 / 无效→登录 | ✓ |
| 总是显示登录页 | 手动选择登录或注册 | |

**User's choice:** Token 检查→自动跳转
**Notes:** 启动时检查 Token

| Option | Description | Selected |
|--------|-------------|----------|
| 地图 SDK 自带聚合 | SDK 原生支持 | ✓ |
| 后端按网格聚合 | 后端聚合更可控 | |
| 不聚合 | 胶囊数量少时可接受 | |

**User's choice:** 地图 SDK 自带聚合
**Notes:** 减少实现复杂度

| Option | Description | Selected |
|--------|-------------|----------|
| 原生 StyleSheet | 无额外依赖 | |
| NativeWind (Tailwind) | Tailwind 语法 | |
| 由 Claude 的裁量权决定 | 将引入用户前端 skill | ✓ |

**User's choice:** 由 Claude 的裁量权决定
**Notes:** 用户将引入前端 skill 指导具体实现

## Claude's Discretion

- Pin 样式（颜色/形状/大小区分锁定状态）
- 热力图视觉风格（颜色渐变、透明度）
- 时间轴卡片的具体样式细节

## Deferred Ideas

None — discussion stayed within phase scope