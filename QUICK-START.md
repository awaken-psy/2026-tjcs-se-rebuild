# 快速上手指南（新 Session 必读）

> 本文档为新开启的 AI Session 提供必要的上下文信息，快速了解项目当前状态。

## 项目概述

**项目名称：** 时光胶囊·校园 (Campus Time Capsule)

**项目类型：** 移动端应用（React Native + Expo） + 后端 API（FastAPI + Python）

**开发人员：** 1人全栈开发

**当前阶段：** v1.5 测试验证阶段

**最近进展：**
- ✅ v1.0 MVP 已完成（2026-04-16）
- ✅ Phase 09 后端API测试完成（55个测试用例全部通过）
- 🔄 Phase 10 前端UI测试进行中

## 当前工作：前端UI测试

### 测试目标
对前端所有页面和功能进行全面测试，确保与后端 API 正确集成。

### 测试范围
31个测试用例，覆盖8个主要模块：
1. 认证页面（4个测试用例）
2. 主页（3个测试用例）
3. 胶囊详情（4个测试用例）
4. 创建/编辑胶囊（5个测试用例）
5. 地图发现（4个测试用例）
6. 社交功能（4个测试用例）
7. 个人中心（4个测试用例）
8. 管理后台（3个测试用例）

详细测试用例见：`.planning/TESTING-v1.5.md`

### 测试执行策略

**重要原则：**
1. **不要改动测试用例** - 当前的测试用例足以覆盖绝大多数API
2. **分板块运行前端测试** - 逐步完善前端项目，使其通过前端测试
3. **不改动后端代码** - 测试所需的后端API已全部通过后端测试
4. **如需改动后端，必须经过批准** - 在修改前告知原因，等待批准

**执行顺序：**
按模块顺序执行测试，每个模块测试完成后总结问题：
- 模块01：认证页面 → 模块02：主页 → 模块03：胶囊详情 → ...
- 每完成一个模块，记录通过的测试用例和失败的问题
- 优先修复阻碍测试的核心功能问题

## 开发环境配置

### 必需的依赖

**前端：**
- Node.js
- npm
- Expo CLI
- 真机或模拟器（需要支持开发客户端）

**后端：**
- Python 3.10+
- Docker & Docker Compose

### 项目结构

```
D:\timecapsule\2026-tjcs-se-rebuild\
├── backend/           # FastAPI 后端
│   ├── app/          # 应用代码
│   ├── tests/        # 测试代码
│   └── logs/         # 后端日志
├── frontend/         # React Native 前端
│   ├── app/          # Expo Router 页面
│   ├── src/          # 源代码
│   │   ├── api/      # API 客户端
│   │   ├── components/  # 组件
│   │   ├── stores/   # 状态管理
│   │   └── utils/    # 工具函数（包括日志系统）
│   ├── docs/         # 前端文档
│   ├── scripts/      # 前端脚本
│   └── logs/         # 前端日志（自动生成）
└── .planning/        # GSD 工作流文档
```

## 启动服务

### 1. 启动后端

```bash
cd backend
docker-compose up
```

后端会自动启动：
- PostgreSQL 数据库
- MinIO 对象存储
- FastAPI 服务器（http://localhost:8000）

### 2. 启动前端（推荐方式）

```bash
cd frontend
npm run start:log
```

这会：
- 启动 Expo 开发服务器
- 自动保存日志到 `frontend/logs/app-YYYY-MM-DD-HH-mm-ss.log`
- 在终端实时显示日志

### 3. 连接真机

1. 确保 手机 和 电脑 在同一网络
2. 扫描终端显示的二维码
3. 安装/打开开发客户端（因为使用了高德地图，必须用开发客户端）

## 日志系统（重要！）

### 前端日志

**位置：** `frontend/logs/app-YYYY-MM-DD-HH-mm-ss.log`

**查看方式：**
```bash
# 实时查看日志
Get-Content frontend\logs\app-*.log -Wait -Tail 50

# 或直接告诉 AI 文件路径
```

**日志内容：**
- 所有 API 请求和响应（自动记录）
- 应用中的错误和警告
- 调试信息

**调试按钮：**
- 应用右下角有 🐛 调试按钮（仅开发环境）
- 可以查看内存中的日志
- 可以导出日志

### 后端日志

**位置：** `backend/logs/app.log`

**查看方式：**
```bash
# 实时查看
docker-compose logs -f backend

# 或查看文件
Get-Content backend\logs\app.log -Wait -Tail 50
```

## 与 AI 协作的方式

### 遇到问题时的标准流程

1. **告诉我你在做什么**
   ```
   我在测试"创建胶囊"功能，填写完表单后点击提交，没有反应
   ```

2. **提供日志文件路径**
   ```
   请查看 frontend/logs/app-2026-04-17-14-30-25.log
   ```

3. **AI 会自动读取日志并分析**

### 常用命令

| 任务 | 命令 |
|------|------|
| 查看项目进度 | `/gsd-progress` |
| 查看测试计划 | Read `.planning/phases/10-frontend-ui-testing/10-PLAN.md` |
| 查看测试文档 | Read `.planning/TESTING-v1.5.md` |
| 查看项目概览 | Read `.planning/PROJECT.md` |
| 清理旧日志 | `npm run clean:logs` |
| 查看当前日志 | `Get-Content frontend/logs/app-*.log -Wait -Tail 50` |

## 重要技术决策

### 为什么必须用开发客户端？

项目使用了 `react-native-amap3d`（高德地图），这是第三方原生模块，**不支持 Expo Go**。

**必须使用：**
```bash
npm run start:log  # 包含 --dev-client 参数
```

### 日志存储策略

- **前端日志：** 每次启动创建新文件，保存在 `frontend/logs/`
- **后端日志：** 追加到 `backend/logs/app.log`
- **内存日志：** 应用运行时保存在内存中，可通过调试按钮查看

## 已知问题

### 活跃的调试会话

1. **capsule-bottom-sheet-missing-interactions** - 胶囊底部面板交互问题（待验证）
2. **register-helper-text-object-error** - 已解决

## 与 AI 协作：快速参考

### 新 Session 第一件事

```
"请阅读 QUICK-START.md，了解项目当前状态"
```

### 遇到问题时

**标准流程：**
1. 告诉你在做什么
2. 提供日志文件路径
3. AI 自动读取并分析

**示例：**
```
我在测试"创建胶囊"功能，提交后没有反应
请查看 frontend/logs/app-2026-04-17-14-30-25.log
```

### AI 可以自动读取的文件

| 文件类型 | 路径 | 说明 |
|----------|------|------|
| 前端日志 | `frontend/logs/*.log` | 最新的日志文件 |
| 后端日志 | `backend/logs/app.log` | 后端运行日志 |
| 测试计划 | `.planning/phases/10-frontend-ui-testing/10-PLAN.md` | 当前测试计划 |
| 测试用例 | `.planning/TESTING-v1.5.md` | 所有测试用例 |
| 项目概览 | `.planning/PROJECT.md` | 项目状态和决策 |
| 快速开始 | `QUICK-START.md` | 本文档 |

### 常用提示词

| 需求 | 提示词 |
|------|--------|
| 了解项目状态 | "请阅读 QUICK-START.md，了解项目当前状态" |
| 查看测试进度 | "我正在做前端UI测试，当前进度如何？" |
| 报告问题 | "我遇到了问题：[描述]，请查看 [日志文件路径]" |
| 请求帮助 | "帮我分析 [日志文件路径] 中的错误" |
| 继续之前的工作 | "请查看 PROJECT.md，告诉我接下来该做什么" |

## 下一步行动

### 立即可以做的

1. 启动服务并开始测试
2. 遇到问题时，提供日志文件路径
3. 根据测试用例逐项验证

### 文档参考

- **快速开始（新Session必读）：** `QUICK-START.md` ← **从这里开始！**
- **测试检查清单：** `.planning/TESTING-v1.5.md` ← **测试时用这个**
- **前端日志指南：** `frontend/docs/LOGGING-GUIDE.md`
- **日志系统使用：** `frontend/src/utils/logger-usage.md`
- **测试计划：** `.planning/phases/10-frontend-ui-testing/10-PLAN.md`
- **测试用例：** `.planning/TESTING-v1.5.md`
- **项目概览：** `.planning/PROJECT.md`
- **路线图：** `.planning/ROADMAP.md`

## GSD 工作流

### 当前状态

- **当前 Milestone：** v1.1
- **当前 Phase：** 10 - 前端UI测试
- **状态：** 1个计划，0个完成

### 常用 GSD 命令

| 命令 | 说明 |
|------|------|
| `/gsd-progress` | 查看项目进度 |
| `/gsd-execute-phase 10` | 执行 Phase 10 的计划 |
| `/gsd-verify-work 10` | 进行用户验收测试 |
| `/gsd-debug` | 开始调试会话 |

## 快速参考

### 测试账号（根据实际情况填写）

```bash
# 普通用户1
邮箱: user1@example.com
密码: password123

# 普通用户2
邮箱: user2@example.com
密码: password123

# 管理员
邮箱: admin@example.com
密码: admin123
```

### API 地址

```
后端 API: http://localhost:8000/api/v1
API 文档: http://localhost:8000/docs
前端服务: http://localhost:19002
```

---

**记住：** 遇到问题时，直接告诉我日志文件路径，AI 会自动读取并分析！
