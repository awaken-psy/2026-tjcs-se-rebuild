# Frontend 文档

本目录包含前端相关的文档和资源。

## 目录结构

```
frontend/
├── docs/                    # 前端文档
│   ├── README.md           # 本文档
│   ├── LOGGING-GUIDE.md    # 日志系统使用指南
│   └── TESTING-CHECKLIST.md # 前端UI测试检查清单
├── scripts/                 # 前端脚本
│   ├── start-with-logs.ps1 # PowerShell 启动脚本（带日志）
│   ├── start-with-logs.bat # 批处理启动脚本（带日志）
│   └── clean-logs.ps1      # 日志清理脚本
├── logs/                    # 前端日志目录（自动生成）
│   └── app-*.log           # 按时间命名的日志文件
└── src/                     # 源代码
    └── utils/
        ├── logger.ts       # 日志系统核心代码
        └── logger-usage.md # 日志系统代码使用指南
```

## 文档说明

### LOGGING-GUIDE.md
前端日志系统使用指南，包含：
- 日志存储位置
- 启动带日志的服务器
- 查看和管理日志
- 与后端日志配合使用

### TESTING-CHECKLIST.md
前端UI测试检查清单，包含：
- 8个测试模块的详细检查项
- 测试前准备
- 测试记录和问题记录表格

## 脚本说明

### start-with-logs.ps1 / start-with-logs.bat
启动前端开发服务器并自动保存日志。

**使用方法：**
```bash
npm run start:log
```

### clean-logs.ps1
清理7天前的旧日志文件。

**使用方法：**
```bash
npm run clean:logs
```

## 日志系统

### 前端日志
- **位置：** `frontend/logs/app-YYYY-MM-DD-HH-mm-ss.log`
- **内容：** 所有 API 请求/响应、应用错误、调试信息
- **管理：** 使用 `npm run clean:logs` 清理旧日志

### 与 AI 协作
遇到问题时，直接提供日志文件路径：
```
请查看 frontend/logs/app-2026-04-17-14-30-25.log
```

AI 会自动读取并分析日志。

## 相关文档

- **项目快速开始：** `QUICK-START.md`（项目根目录）
- **项目概览：** `.planning/PROJECT.md`
- **测试计划：** `.planning/phases/10-frontend-ui-testing/10-PLAN.md`
- **测试用例：** `.planning/TESTING-v1.5.md`
