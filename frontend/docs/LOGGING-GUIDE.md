# 前端日志系统使用指南

## 概述

日志会自动保存到 `frontend/logs/` 目录，按时间命名，方便查看和历史对比。

## 快速开始

### 启动带日志记录的开发服务器

```bash
cd frontend
npm run start:log
```

### 或者直接运行脚本

```bash
# PowerShell
.\scripts\start-with-logs.ps1

# 批处理（更通用）
scripts\start-with-logs.bat
```

## 日志文件

### 存储位置

```
frontend/logs/
├── app-2026-04-17-14-30-25.log  # 按启动时间命名
├── app-2026-04-17-15-45-10.log
└── app-2026-04-17-16-20-33.log
```

### 日志内容示例

```
[2026-04-17 14:30:25] [INFO] [APIClient] API GET /api/v1/capsules
  Data: {"count": 10}

[2026-04-17 14:30:26] [ERROR] [AuthService] Login failed
  Data: {"error": "Invalid credentials"}
  Stack: Error: Invalid credentials
    at AuthService.login (src/api/auth.ts:45:10)
    ...
```

## 常用命令

### 启动服务器

| 命令 | 说明 |
|------|------|
| `npm start` | 普通启动，不保存日志 |
| `npm run start:log` | 启动并自动保存日志 ✅ 推荐 |
| `.\scripts\start-with-logs.ps1` | PowerShell 脚本启动 |
| `scripts\start-with-logs.bat` | 批处理脚本启动 |

### 管理日志

| 命令 | 说明 |
|------|------|
| `npm run clean:logs` | 清理7天前的旧日志 |
| `.\scripts\clean-logs.ps1` | 手动运行清理脚本 |

## 使用场景

### 场景 1：正常开发测试

```bash
npm run start:log
```

- 日志自动保存到 `logs/app-YYYY-MM-DD-HH-mm-ss.log`
- 终端实时显示日志
- 遇到问题时，直接告诉我日志文件路径

### 场景 2：对比两次测试

```bash
# 第一次测试
npm run start:log
# 日志保存到：logs/app-2026-04-17-14-30-25.log

# 修复后再次测试
npm run start:log
# 日志保存到：logs/app-2026-04-17-15-45-10.log
```

两个日志文件可以对比，看修复是否有效。

### 场景 3：清理旧日志

```bash
npm run clean:logs
```

自动删除7天前的日志文件。

## 告诉我日志的方式

### 方式 1：告诉我文件路径

```
请查看 frontend/logs/app-2026-04-17-14-30-25.log
```

我会直接读取这个文件。

### 方式 2：复制日志内容

直接复制日志文件内容发给我。

### 方式 3：用调试按钮导出

在应用中点击调试按钮 → 导出日志 → 发给我。

## 注意事项

1. **每次启动创建新日志文件** - 方便追踪不同会话
2. **日志文件不会自动删除** - 定期运行 `npm run clean:logs`
3. **日志包含所有终端输出** - 包括警告、错误、调试信息
4. **文件大小无限制** - 但一般不会太大

## 故障排查

### 脚本无法运行

如果 PowerShell 脚本无法运行，尝试：

```powershell
# 允许运行脚本
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

或者使用批处理脚本：

```bash
scripts\start-with-logs.bat
```

### 日志文件为空

- 确保服务器正在运行
- 确保产生了日志（有 API 调用或错误）
- 检查终端是否有输出

## 与后端日志配合

后端日志保存在：
```
backend/logs/app.log
```

前端日志保存在：
```
frontend/logs/app-YYYY-MM-DD-HH-mm-ss.log
```

遇到问题时，可以同时查看两个日志文件。
