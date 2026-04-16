# Frontend 文件结构整理说明

## 整理前

```
frontend/
├── LOGGING-GUIDE.md          # 日志指南（根目录）
├── TESTING-CHECKLIST.md      # 测试清单（根目录）
├── start-with-logs.ps1       # 启动脚本（根目录）
├── start-with-logs.bat       # 启动脚本（根目录）
├── clean-logs.ps1            # 清理脚本（根目录）
└── src/
    └── utils/
        ├── logger.ts         # 日志核心代码
        └── logger-usage.md   # 日志使用指南
```

## 整理后

```
frontend/
├── docs/                     # 文档目录
│   ├── README.md            # 文档索引
│   ├── LOGGING-GUIDE.md     # 日志系统使用指南
│   └── TESTING-CHECKLIST.md # 前端UI测试检查清单
├── scripts/                  # 脚本目录
│   ├── start-with-logs.ps1  # PowerShell 启动脚本
│   ├── start-with-logs.bat  # 批处理启动脚本
│   └── clean-logs.ps1       # 日志清理脚本
├── logs/                     # 日志目录（自动生成）
│   └── app-*.log            # 按时间命名的日志文件
└── src/
    └── utils/
        ├── logger.ts        # 日志核心代码
        └── logger-usage.md  # 日志代码使用指南
```

## 变更内容

### 1. 创建新目录
- `docs/` - 存放所有前端文档
- `scripts/` - 存放所有前端脚本
- `logs/` - 存放日志文件（已存在 .gitignore）

### 2. 移动文件
- `LOGGING-GUIDE.md` → `docs/LOGGING-GUIDE.md`
- `TESTING-CHECKLIST.md` → `docs/TESTING-CHECKLIST.md`
- `start-with-logs.ps1` → `scripts/start-with-logs.ps1`
- `start-with-logs.bat` → `scripts/start-with-logs.bat`
- `clean-logs.ps1` → `scripts/clean-logs.ps1`

### 3. 更新文件
- `package.json` - 更新脚本路径（`./scripts/...`）
- `docs/LOGGING-GUIDE.md` - 更新脚本路径引用
- `QUICK-START.md` - 更新文档路径和项目结构说明

### 4. 新增文件
- `docs/README.md` - 文档索引和说明
- `FRONTEND-STRUCTURE.md` - 本文档

## 使用方式

### 启动前端（带日志）
```bash
npm run start:log
```

### 清理日志
```bash
npm run clean:logs
```

### 查看文档
- 日志系统指南：`frontend/docs/LOGGING-GUIDE.md`
- 测试检查清单：`frontend/docs/TESTING-CHECKLIST.md`
- 文档索引：`frontend/docs/README.md`

## 优势

1. **结构清晰** - 文档、脚本、日志各自分开
2. **易于维护** - 新增文档或脚本有明确位置
3. **根目录整洁** - 减少根目录的文件数量
4. **路径一致** - 所有文档路径统一更新

## 注意事项

- `package.json` 中的脚本路径已更新，无需修改使用方式
- `.gitignore` 已配置忽略 `logs/` 目录
- 所有路径引用已同步更新
