/**
 * 调试按钮组件
 * 提供一个浮动按钮，用于打开日志查看器和其他调试功能
 */

import React, { useState } from 'react';
import { View, StyleSheet, Platform, TouchableOpacity, Text } from 'react-native';
import { FAB, Portal, Menu, IconButton } from 'react-native-paper';
import { LoggerViewer } from './LoggerViewer';
import { LogManager } from '../utils/logger';

interface DebugButtonProps {
  visible?: boolean;
}

export function DebugButton({ visible = __DEV__ }: DebugButtonProps) {
  const [logViewerVisible, setLogViewerVisible] = useState(false);
  const [menuVisible, setMenuVisible] = useState(false);

  const openMenu = () => setMenuVisible(true);
  const closeMenu = () => setMenuVisible(false);

  const handleShowLogs = () => {
    closeMenu();
    setLogViewerVisible(true);
  };

  const handleClearLogs = () => {
    closeMenu();
    LogManager.clearLogs();
    console.log('Logs cleared');
  };

  const handleExportLogs = async () => {
    closeMenu();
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
      // 移动平台：复制到剪贴板（需要 expo-clipboard）
      console.log('Logs ready for export:', logsText.substring(0, 200) + '...');
    }
  };

  const handleShowStats = () => {
    closeMenu();
    const allLogs = LogManager.getAllLogs();
    const errorLogs = LogManager.getErrorLogs();
    console.log('=== 日志统计 ===');
    console.log(`总日志数: ${allLogs.length}`);
    console.log(`错误日志数: ${errorLogs.length}`);
    console.log(`最近日志:`, allLogs.slice(-5));
  };

  if (!visible) {
    return null;
  }

  return (
    <>
      <FAB
        icon="bug"
        style={styles.fab}
        onPress={openMenu}
        label="调试"
      />

      <Portal>
        <Menu
          visible={menuVisible}
          onDismiss={closeMenu}
          anchor={<FAB icon="bug" style={{ display: 'none' }} />}
          contentStyle={styles.menuContent}
        >
          <Menu.Item
            leadingIcon="file-document"
            onPress={handleShowLogs}
            title="查看日志"
          />
          <Menu.Item
            leadingIcon="delete"
            onPress={handleClearLogs}
            title="清空日志"
          />
          <Menu.Item
            leadingIcon="export"
            onPress={handleExportLogs}
            title="导出日志"
          />
          <Menu.Item
            leadingIcon="chart-bar"
            onPress={handleShowStats}
            title="日志统计"
          />
        </Menu>

        <LoggerViewer
          visible={logViewerVisible}
          onClose={() => setLogViewerVisible(false)}
        />
      </Portal>
    </>
  );
}

const styles = StyleSheet.create({
  fab: {
    position: 'absolute',
    right: 16,
    bottom: 80,
  },
  menuContent: {
    width: 200,
  },
});
