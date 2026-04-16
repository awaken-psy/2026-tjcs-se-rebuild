# 前端日志系统使用指南

## 概述

这是一个简单易用的日志系统，可以帮助你在开发和测试过程中追踪应用的行为和错误。

## 快速开始

### 1. 在应用中集成调试按钮

在你的主布局文件中添加 `DebugButton` 组件：

```tsx
// frontend/app/_layout.tsx
import { DebugButton } from '@/components/DebugButton';

function RootLayoutNav() {
  // ... 其他代码

  return (
    <PaperProvider>
      <ThemeProvider value={colorScheme === 'dark' ? DarkTheme : DefaultTheme}>
        <Stack screenOptions={{ headerShown: false }}>
          <Stack.Screen name="(auth)" options={{ headerShown: false }} />
          <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
        </Stack>

        {/* 添加调试按钮 */}
        <DebugButton />
      </ThemeProvider>
    </PaperProvider>
  );
}
```

### 2. 在代码中使用日志

```tsx
import { getLogger } from '@/utils/logger';

// 创建一个 logger 实例
const logger = getLogger('MyComponent');

function MyComponent() {
  const handleClick = () => {
    // DEBUG 级别：详细的调试信息
    logger.debug('Button clicked', { buttonId: 'submit', count: 1 });

    // INFO 级别：一般信息
    logger.info('Form submitted', { formData });

    // WARN 级别：警告信息
    logger.warn('API response slow', { duration: 3000 });

    // ERROR 级别：错误信息
    try {
      await apiCall();
    } catch (error) {
      logger.error('API call failed', error, { endpoint: '/api/users' });
    }
  };

  return <Button onPress={handleClick}>Click</Button>;
}
```

### 3. 在 API 调用中使用（已自动集成）

日志系统已经集成到 `api/client.ts` 中，所有 API 请求和响应都会自动记录，无需额外配置。

## 日志级别

| 级别 | 用途 | 示例 |
|------|------|------|
| DEBUG | 详细的调试信息 | 变量值、函数参数 |
| INFO | 一般信息 | API 调用成功、状态变更 |
| WARN | 警告信息 | 慢请求、即将废弃的功能 |
| ERROR | 错误信息 | API 失败、异常捕获 |

## 调试按钮功能

点击右下角的"调试"按钮（仅开发环境显示），可以访问以下功能：

1. **查看日志** - 打开日志查看器，查看所有日志
2. **清空日志** - 清空当前缓存的日志
3. **导出日志** - 将日志导出为文本文件（Web）或复制到剪贴板（移动端）
4. **日志统计** - 在控制台显示日志统计信息

## 日志查看器功能

日志查看器提供以下功能：

- **按级别筛选** - 查看 DEBUG/INFO/WARN/ERROR 或全部日志
- **搜索日志** - 按关键词搜索日志内容
- **查看详情** - 点击日志条目查看详细信息
- **导出日志** - 将日志导出为文本文件

## 日志管理

你也可以通过代码直接管理日志：

```tsx
import { LogManager } from '@/utils/logger';

// 获取所有日志
const allLogs = LogManager.getAllLogs();

// 获取错误日志
const errors = LogManager.getErrorLogs();

// 按标签过滤
const apiLogs = LogManager.getLogsByTag('APIClient');

// 清空日志
LogManager.clearLogs();

// 导出日志
const logsText = LogManager.exportLogs('text');
const logsJson = LogManager.exportLogs('json');

// 设置最小日志级别
import { LogLevel } from '@/utils/logger';
LogManager.setMinLevel(LogLevel.INFO); // 只记录 INFO 及以上级别
```

## 测试时的使用方法

### 方式 1：通过调试按钮查看（推荐）

1. 在应用中点击右下角的"调试"按钮
2. 选择"查看日志"
3. 在日志查看器中查看所有日志
4. 遇到问题时，可以：
   - 按级别筛选（比如只看 ERROR）
   - 搜索关键词
   - 点击日志条目查看详细信息
   - 点击"导出"将日志发给我

### 方式 2：通过控制台查看

运行 `npm start` 后，所有日志也会输出到终端：

```bash
npm start
```

终端会显示所有日志，你可以直接截图或复制错误部分给我。

### 方式 3：导出日志文件

1. 点击"调试"按钮
2. 选择"导出日志"
3. 将导出的文本文件发给我

## 最佳实践

1. **在关键操作处添加日志**
   ```tsx
   logger.info('User logged in', { userId: user.id });
   logger.info('Capsule created', { capsuleId: capsule.id });
   ```

2. **在错误处理中记录错误**
   ```tsx
   try {
     await someAsyncOperation();
   } catch (error) {
     logger.error('Operation failed', error, { context: 'some context' });
   }
   ```

3. **在组件生命周期中记录状态**
   ```tsx
   useEffect(() => {
     logger.debug('Component mounted', { props });

     return () => {
       logger.debug('Component unmounted');
     };
   }, []);
   ```

4. **使用有意义的标签**
   ```tsx
   // 好的示例
   const authLogger = getLogger('AuthService');
   const mapLogger = getLogger('MapComponent');

   // 不好的示例
   const logger = getLogger('log');
   ```

## 注意事项

1. 调试按钮仅在开发环境（`__DEV__` 为 true）时显示
2. 日志默认存储在内存中，应用重启后会清空
3. 生产环境建议设置更高的最小日志级别以减少性能影响
4. 日志会自动显示调用者的文件名和行号，方便定位问题

## 故障排查

如果调试按钮不显示：

1. 确认 `__DEV__` 为 true（开发模式）
2. 检查是否正确导入和放置了 `DebugButton` 组件
3. 检查是否有其他组件遮挡了按钮位置
