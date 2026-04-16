/**
 * 前端日志系统
 * 用于统一管理和记录应用日志，方便调试和问题追踪
 */

export enum LogLevel {
  DEBUG = 0,
  INFO = 1,
  WARN = 2,
  ERROR = 3,
}

export interface LogEntry {
  timestamp: string;
  level: LogLevel;
  levelName: string;
  tag: string;
  message: string;
  data?: any;
  stack?: string;
}

// 日志配置
const LOG_CONFIG = {
  minLevel: LogLevel.DEBUG, // 最小日志级别，低于此级别不记录
  maxEntries: 100, // 内存中最多保留的日志条数
  enableConsole: true, // 是否输出到控制台
  enableFile: false, // 是否保存到文件（React Native 需要额外库）
};

// 内存中的日志存储
let logBuffer: LogEntry[] = [];

// 日志级别名称映射
const LEVEL_NAMES: Record<LogLevel, string> = {
  [LogLevel.DEBUG]: 'DEBUG',
  [LogLevel.INFO]: 'INFO',
  [LogLevel.WARN]: 'WARN',
  [LogLevel.ERROR]: 'ERROR',
};

// 格式化时间戳
function formatTimestamp(date: Date): string {
  return date.toISOString().replace('T', ' ').substring(0, 19);
}

// 添加日志到缓冲区
function addToBuffer(entry: LogEntry) {
  logBuffer.push(entry);
  // 保持缓冲区大小
  if (logBuffer.length > LOG_CONFIG.maxEntries) {
    logBuffer = logBuffer.slice(-LOG_CONFIG.maxEntries);
  }
}

// 获取调用者信息
function getCallerInfo(): string {
  const stack = new Error().stack;
  if (!stack) return '';

  // 跳过 logger 内部调用，获取调用 logger 的位置
  const lines = stack.split('\n');
  if (lines.length > 3) {
    const callerLine = lines[3];
    // 提取文件名和行号
    const match = callerLine.match(/at .* \(([^)]+)\)|at (.+)/);
    if (match) {
      return match[1] || match[2] || '';
    }
  }
  return '';
}

// 格式化日志条目
function formatLogEntry(entry: LogEntry): string {
  let output = `[${entry.timestamp}] [${entry.levelName}] [${entry.tag}] ${entry.message}`;
  if (entry.data) {
    output += `\n  Data: ${JSON.stringify(entry.data, null, 2)}`;
  }
  if (entry.stack) {
    output += `\n  Stack: ${entry.stack}`;
  }
  return output;
}

// 核心日志函数
function log(level: LogLevel, tag: string, message: string, data?: any, error?: Error) {
  const entry: LogEntry = {
    timestamp: formatTimestamp(new Date()),
    level,
    levelName: LEVEL_NAMES[level],
    tag,
    message,
    data,
    stack: error?.stack,
  };

  // 检查是否应该记录
  if (level < LOG_CONFIG.minLevel) {
    return;
  }

  // 添加到缓冲区
  addToBuffer(entry);

  // 输出到控制台
  if (LOG_CONFIG.enableConsole) {
    const formatted = formatLogEntry(entry);
    switch (level) {
      case LogLevel.DEBUG:
        console.log(formatted);
        break;
      case LogLevel.INFO:
        console.info(formatted);
        break;
      case LogLevel.WARN:
        console.warn(formatted);
        break;
      case LogLevel.ERROR:
        console.error(formatted);
        break;
    }
  }
}

// 日志类
export class Logger {
  private tag: string;

  constructor(tag: string) {
    this.tag = tag;
  }

  debug(message: string, data?: any) {
    log(LogLevel.DEBUG, this.tag, message, data);
  }

  info(message: string, data?: any) {
    log(LogLevel.INFO, this.tag, message, data);
  }

  warn(message: string, data?: any) {
    log(LogLevel.WARN, this.tag, message, data);
  }

  error(message: string, error?: Error | any, data?: any) {
    if (error instanceof Error) {
      log(LogLevel.ERROR, this.tag, message, data, error);
    } else {
      log(LogLevel.ERROR, this.tag, message, { error, data });
    }
  }

  // 请求/响应日志（用于API调用）
  apiRequest(method: string, url: string, data?: any) {
    const msg = `API ${method} ${url}`;
    if (data && Object.keys(data).length > 0) {
      this.info(msg, data);
    } else {
      this.info(msg);
    }
  }

  apiResponse(method: string, url: string, status: number, data?: any) {
    const msg = `API ${method} ${url} - ${status}`;
    if (data && Object.keys(data).length > 0) {
      this.info(msg, data);
    } else {
      this.info(msg);
    }
  }

  apiError(method: string, url: string, error: any) {
    this.error(`API ${method} ${url} failed`, error);
  }
}

// 工厂函数
const loggers = new Map<string, Logger>();

export function getLogger(tag: string): Logger {
  if (!loggers.has(tag)) {
    loggers.set(tag, new Logger(tag));
  }
  return loggers.get(tag)!;
}

// 日志管理功能
export const LogManager = {
  // 获取所有日志
  getAllLogs(): LogEntry[] {
    return [...logBuffer];
  },

  // 获取特定级别的日志
  getLogsByLevel(level: LogLevel): LogEntry[] {
    return logBuffer.filter(entry => entry.level === level);
  },

  // 获取特定标签的日志
  getLogsByTag(tag: string): LogEntry[] {
    return logBuffer.filter(entry => entry.tag === tag);
  },

  // 获取错误日志
  getErrorLogs(): LogEntry[] {
    return this.getLogsByLevel(LogLevel.ERROR);
  },

  // 清空日志
  clearLogs(): void {
    logBuffer = [];
  },

  // 导出日志为字符串
  exportLogs(format: 'text' | 'json' = 'text'): string {
    if (format === 'json') {
      return JSON.stringify(logBuffer, null, 2);
    }
    return logBuffer.map(entry => formatLogEntry(entry)).join('\n\n' + '='.repeat(80) + '\n\n');
  },

  // 设置最小日志级别
  setMinLevel(level: LogLevel): void {
    LOG_CONFIG.minLevel = level;
  },

  // 启用/禁用控制台输出
  setConsoleOutput(enabled: boolean): void {
    LOG_CONFIG.enableConsole = enabled;
  },
};

// 全局错误处理初始化函数
let errorHandlerInitialized = false;

export function initializeGlobalErrorHandler() {
  if (errorHandlerInitialized) {
    return;
  }

  errorHandlerInitialized = true;

  const errorHandler = (error: Error, isFatal?: boolean) => {
    const logger = getLogger('GlobalError');
    logger.error(isFatal ? 'Fatal error' : 'Error', error, { isFatal });
  };

  // React Native 错误处理
  if (typeof ErrorUtils !== 'undefined') {
    ErrorUtils.setGlobalHandler(errorHandler);
  }

  // Web 错误处理 - 只在真正的浏览器环境中
  // React Native 中 window 对象存在但没有 addEventListener，所以需要更严格的检查
  if (typeof window !== 'undefined' &&
      typeof window.addEventListener === 'function' &&
      typeof document !== 'undefined' &&
      typeof document.createElement === 'function') {
    window.addEventListener('error', (event) => {
      errorHandler(event.error || new Error(event.message));
    });

    window.addEventListener('unhandledrejection', (event) => {
      errorHandler(new Error(`Unhandled promise rejection: ${event.reason}`));
    });
  }
}
