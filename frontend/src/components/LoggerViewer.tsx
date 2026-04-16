/**
 * 日志查看器组件
 * 用于在应用中查看和管理日志
 */

import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  ScrollView,
  TouchableOpacity,
  StyleSheet,
  Modal,
  SafeAreaView,
  TextInput,
  Alert,
  Share,
  Platform,
} from 'react-native';
import { Portal, Button, Chip, SegmentedButtons } from 'react-native-paper';
import { LogManager, LogLevel, LogEntry } from '../utils/logger';

interface LoggerViewerProps {
  visible: boolean;
  onClose: () => void;
}

type FilterLevel = 'all' | 'debug' | 'info' | 'warn' | 'error';

export function LoggerViewer({ visible, onClose }: LoggerViewerProps) {
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [filterLevel, setFilterLevel] = useState<FilterLevel>('all');
  const [filterTag, setFilterTag] = useState('');
  const [searchText, setSearchText] = useState('');
  const [selectedLog, setSelectedLog] = useState<LogEntry | null>(null);

  // 加载日志
  const loadLogs = () => {
    let filteredLogs = LogManager.getAllLogs();

    // 按级别过滤
    if (filterLevel !== 'all') {
      const levelMap: Record<FilterLevel, LogLevel> = {
        debug: LogLevel.DEBUG,
        info: LogLevel.INFO,
        warn: LogLevel.WARN,
        error: LogLevel.ERROR,
      };
      filteredLogs = filteredLogs.filter(log => log.level === levelMap[filterLevel]);
    }

    // 按标签过滤
    if (filterTag) {
      filteredLogs = filteredLogs.filter(log => log.tag.toLowerCase().includes(filterTag.toLowerCase()));
    }

    // 按搜索文本过滤
    if (searchText) {
      const searchLower = searchText.toLowerCase();
      filteredLogs = filteredLogs.filter(log =>
        log.message.toLowerCase().includes(searchLower) ||
        log.tag.toLowerCase().includes(searchLower) ||
        JSON.stringify(log.data).toLowerCase().includes(searchLower)
      );
    }

    setLogs(filteredLogs);
  };

  useEffect(() => {
    if (visible) {
      loadLogs();
    }
  }, [visible, filterLevel, filterTag, searchText]);

  // 清空日志
  const handleClearLogs = () => {
    Alert.alert(
      '清空日志',
      '确定要清空所有日志吗？',
      [
        { text: '取消', style: 'cancel' },
        {
          text: '确定',
          style: 'destructive',
          onPress: () => {
            LogManager.clearLogs();
            loadLogs();
          },
        },
      ]
    );
  };

  // 导出日志
  const handleExportLogs = async () => {
    try {
      const logsText = LogManager.exportLogs('text');
      if (Platform.OS === 'web') {
        // Web 平台：下载文件
        const blob = new Blob([logsText], { type: 'text/plain' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `app-logs-${new Date().toISOString().split('T')[0]}.txt`;
        a.click();
        URL.revokeObjectURL(url);
      } else {
        // 移动平台：分享文本
        await Share.share({
          message: logsText,
          title: '应用日志',
        });
      }
    } catch (error) {
      Alert.alert('导出失败', String(error));
    }
  };

  // 复制日志详情
  const handleCopyLog = (log: LogEntry) => {
    const logText = `[${log.timestamp}] [${log.levelName}] [${log.tag}] ${log.message}`;
    // 这里可以添加剪贴板功能
    Alert.alert('日志详情', logText);
  };

  // 获取日志项的背景色
  const getLogBackgroundColor = (level: LogLevel) => {
    switch (level) {
      case LogLevel.DEBUG:
        return '#f5f5f5';
      case LogLevel.INFO:
        return '#e3f2fd';
      case LogLevel.WARN:
        return '#fff3e0';
      case LogLevel.ERROR:
        return '#ffebee';
      default:
        return '#ffffff';
    }
  };

  // 获取日志项的文字颜色
  const getLogTextColor = (level: LogLevel) => {
    switch (level) {
      case LogLevel.DEBUG:
        return '#757575';
      case LogLevel.INFO:
        return '#1976d2';
      case LogLevel.WARN:
        return '#f57c00';
      case LogLevel.ERROR:
        return '#d32f2f';
      default:
        return '#000000';
    }
  };

  return (
    <Portal>
      <Modal visible={visible} animationType="slide" onRequestClose={onClose}>
        <SafeAreaView style={styles.container}>
          <View style={styles.header}>
            <Text style={styles.headerTitle}>日志查看器</Text>
            <View style={styles.headerActions}>
              <Button onPress={handleClearLogs}>清空</Button>
              <Button onPress={handleExportLogs}>导出</Button>
              <Button onPress={onClose}>关闭</Button>
            </View>
          </View>

          {/* 过滤器 */}
          <View style={styles.filters}>
            <SegmentedButtons
              value={filterLevel}
              onValueChange={(value) => setFilterLevel(value as FilterLevel)}
              buttons={[
                { value: 'all', label: '全部' },
                { value: 'debug', label: 'DEBUG' },
                { value: 'info', label: 'INFO' },
                { value: 'warn', label: 'WARN' },
                { value: 'error', label: 'ERROR' },
              ]}
              style={styles.segmentedButtons}
            />
            <TextInput
              style={styles.searchInput}
              placeholder="搜索日志..."
              value={searchText}
              onChangeText={setSearchText}
              placeholderTextColor="#999"
            />
          </View>

          {/* 日志统计 */}
          <View style={styles.stats}>
            <Text style={styles.statText}>
              共 {logs.length} 条日志
              {filterLevel !== 'all' && ` (筛选: ${filterLevel.toUpperCase()})`}
            </Text>
            <Button mode="contained" onPress={loadLogs} compact>
              刷新
            </Button>
          </View>

          {/* 日志列表 */}
          <ScrollView style={styles.logList}>
            {logs.length === 0 ? (
              <View style={styles.emptyContainer}>
                <Text style={styles.emptyText}>暂无日志</Text>
              </View>
            ) : (
              logs.map((log, index) => (
                <TouchableOpacity
                  key={index}
                  style={[
                    styles.logItem,
                    { backgroundColor: getLogBackgroundColor(log.level) },
                  ]}
                  onPress={() => setSelectedLog(log)}
                  onLongPress={() => handleCopyLog(log)}
                >
                  <View style={styles.logHeader}>
                    <Text style={[styles.logLevel, { color: getLogTextColor(log.level) }]}>
                      {log.levelName}
                    </Text>
                    <Text style={styles.logTag}>{log.tag}</Text>
                    <Text style={styles.logTime}>{log.timestamp.split(' ')[1]}</Text>
                  </View>
                  <Text style={styles.logMessage} numberOfLines={2}>
                    {log.message}
                  </Text>
                  {log.data && (
                    <Text style={styles.logData} numberOfLines={1}>
                      {typeof log.data === 'object'
                        ? JSON.stringify(log.data).substring(0, 100)
                        : String(log.data)}
                    </Text>
                  )}
                </TouchableOpacity>
              ))
            )}
          </ScrollView>

          {/* 日志详情模态框 */}
          <Modal visible={!!selectedLog} transparent animationType="fade">
            <TouchableOpacity
              style={styles.modalOverlay}
              activeOpacity={1}
              onPress={() => setSelectedLog(null)}
            >
              <View style={styles.modalContent}>
                <Text style={styles.modalTitle}>日志详情</Text>
                <ScrollView style={styles.modalBody}>
                  {selectedLog && (
                    <>
                      <Text style={styles.modalLabel}>时间：</Text>
                      <Text style={styles.modalValue}>{selectedLog.timestamp}</Text>

                      <Text style={styles.modalLabel}>级别：</Text>
                      <Text
                        style={[
                          styles.modalValue,
                          { color: getLogTextColor(selectedLog.level) },
                        ]}
                      >
                        {selectedLog.levelName}
                      </Text>

                      <Text style={styles.modalLabel}>标签：</Text>
                      <Text style={styles.modalValue}>{selectedLog.tag}</Text>

                      <Text style={styles.modalLabel}>消息：</Text>
                      <Text style={styles.modalValue}>{selectedLog.message}</Text>

                      {selectedLog.data && (
                        <>
                          <Text style={styles.modalLabel}>数据：</Text>
                          <Text style={styles.modalValue}>
                            {JSON.stringify(selectedLog.data, null, 2)}
                          </Text>
                        </>
                      )}

                      {selectedLog.stack && (
                        <>
                          <Text style={styles.modalLabel}>堆栈：</Text>
                          <Text style={styles.modalStack}>{selectedLog.stack}</Text>
                        </>
                      )}
                    </>
                  )}
                </ScrollView>
                <Button mode="contained" onPress={() => setSelectedLog(null)}>
                  关闭
                </Button>
              </View>
            </TouchableOpacity>
          </Modal>
        </SafeAreaView>
      </Modal>
    </Portal>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#fff',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#e0e0e0',
  },
  headerTitle: {
    fontSize: 20,
    fontWeight: 'bold',
  },
  headerActions: {
    flexDirection: 'row',
    gap: 8,
  },
  filters: {
    padding: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#e0e0e0',
  },
  segmentedButtons: {
    marginBottom: 12,
  },
  searchInput: {
    borderWidth: 1,
    borderColor: '#e0e0e0',
    borderRadius: 8,
    padding: 12,
    fontSize: 14,
  },
  stats: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 12,
    paddingHorizontal: 16,
    backgroundColor: '#f5f5f5',
  },
  statText: {
    fontSize: 12,
    color: '#666',
  },
  logList: {
    flex: 1,
  },
  emptyContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 32,
  },
  emptyText: {
    fontSize: 16,
    color: '#999',
  },
  logItem: {
    padding: 12,
    borderBottomWidth: 1,
    borderBottomColor: '#e0e0e0',
  },
  logHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 4,
  },
  logLevel: {
    fontSize: 12,
    fontWeight: 'bold',
    marginRight: 8,
    minWidth: 50,
  },
  logTag: {
    fontSize: 12,
    color: '#666',
    flex: 1,
  },
  logTime: {
    fontSize: 12,
    color: '#999',
  },
  logMessage: {
    fontSize: 14,
    marginBottom: 4,
  },
  logData: {
    fontSize: 12,
    color: '#666',
    fontFamily: Platform.OS === 'ios' ? 'Courier' : 'monospace',
  },
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(0, 0, 0, 0.5)',
    justifyContent: 'center',
    padding: 16,
  },
  modalContent: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 16,
    maxHeight: '80%',
  },
  modalTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    marginBottom: 12,
    textAlign: 'center',
  },
  modalBody: {
    maxHeight: 400,
    marginBottom: 16,
  },
  modalLabel: {
    fontSize: 12,
    fontWeight: 'bold',
    marginTop: 8,
    marginBottom: 4,
  },
  modalValue: {
    fontSize: 14,
    fontFamily: Platform.OS === 'ios' ? 'Courier' : 'monospace',
  },
  modalStack: {
    fontSize: 10,
    fontFamily: Platform.OS === 'ios' ? 'Courier' : 'monospace',
    color: '#666',
  },
});
