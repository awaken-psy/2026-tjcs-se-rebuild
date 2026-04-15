import { View, FlatList, StyleSheet, RefreshControl } from 'react-native';
import { useEffect, useState } from 'react';
import { Card, ActivityIndicator, Text, Button } from 'react-native-paper';
import { useAdminStore } from '../../src/stores/adminStore';
import type { AdminLog } from '../../src/types/admin';
import MaterialIcons from '@expo/vector-icons/MaterialIcons';

const ACTION_TYPE_LABELS: Record<string, string> = {
  report_dismiss: '驳回举报',
  report_confirm_capsule_delete: '确认举报-删除胶囊',
  report_confirm_user_warn: '确认举报-警告用户',
  report_confirm_user_ban: '确认举报-封禁用户',
  user_ban: '封禁用户',
  user_unban: '解封用户',
};

const ACTION_TYPE_ICONS: Record<string, string> = {
  report_dismiss: 'cancel',
  report_confirm_capsule_delete: 'delete',
  report_confirm_user_warn: 'warning',
  report_confirm_user_ban: 'block',
  user_ban: 'block',
  user_unban: 'check-circle',
};

const ACTION_TYPE_COLORS: Record<string, string> = {
  report_dismiss: '#FF9800',
  report_confirm_capsule_delete: '#E53935',
  report_confirm_user_warn: '#FF9800',
  report_confirm_user_ban: '#E53935',
  user_ban: '#E53935',
  user_unban: '#4CAF50',
};

export default function LogsScreen() {
  const { logs, isLoadingLogs, logsTotal, logsPage, fetchLogs } = useAdminStore();
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    fetchLogs();
  }, []);

  const handleRefresh = async () => {
    setRefreshing(true);
    await fetchLogs(1);
    setRefreshing(false);
  };

  const handleLoadMore = () => {
    if (logs.length < logsTotal) {
      fetchLogs(logsPage + 1);
    }
  };

  const getActionTypeLabel = (actionType: string): string => {
    return ACTION_TYPE_LABELS[actionType] || actionType;
  };

  const getActionTypeIcon = (actionType: string): string => {
    return ACTION_TYPE_ICONS[actionType] || 'info';
  };

  const getActionTypeColor = (actionType: string): string => {
    return ACTION_TYPE_COLORS[actionType] || '#2f95dc';
  };

  const renderLogItem = ({ item }: { item: AdminLog }) => (
    <Card style={styles.card}>
      <Card.Content>
        <View style={styles.logHeader}>
          <View style={styles.iconContainer}>
            <MaterialIcons
              name={getActionTypeIcon(item.action_type) as any}
              size={20}
              color={getActionTypeColor(item.action_type)}
            />
          </View>
          <Text style={styles.actionType} numberOfLines={1}>
            {getActionTypeLabel(item.action_type)}
          </Text>
        </View>
        <View style={styles.logDetails}>
          <View style={styles.detailRow}>
            <Text style={styles.detailLabel}>操作人:</Text>
            <Text style={styles.detailValue}>
              {item.admin_name || `ID:${item.admin_id}`}
            </Text>
          </View>
          <View style={styles.detailRow}>
            <Text style={styles.detailLabel}>目标类型:</Text>
            <Text style={styles.detailValue}>{item.target_type}</Text>
          </View>
          <View style={styles.detailRow}>
            <Text style={styles.detailLabel}>目标ID:</Text>
            <Text style={styles.detailValue}>{item.target_id}</Text>
          </View>
          <View style={styles.detailRow}>
            <MaterialIcons name="schedule" size={12} color="#999" />
            <Text style={styles.timestamp}>
              {new Date(item.created_at).toLocaleString('zh-CN')}
            </Text>
          </View>
        </View>
      </Card.Content>
    </Card>
  );

  const renderEmptyState = () => (
    <View style={styles.emptyContainer}>
      <MaterialIcons name="history" size={64} color="#999" />
      <Text style={styles.emptyTitle}>暂无操作记录</Text>
      <Text style={styles.emptySubtitle}>管理操作将在此显示</Text>
    </View>
  );

  const renderLoadMoreButton = () => {
    if (logs.length >= logsTotal) return null;
    return (
      <Button
        mode="outlined"
        onPress={handleLoadMore}
        style={styles.loadMoreButton}
        loading={isLoadingLogs}
        disabled={isLoadingLogs}
      >
        加载更多
      </Button>
    );
  };

  return (
    <View style={styles.container}>
      <Text style={styles.title}>操作日志</Text>
      {isLoadingLogs && !refreshing ? (
        <View style={styles.loadingContainer}>
          <ActivityIndicator size="large" color="#2f95dc" />
        </View>
      ) : (
        <FlatList
          data={logs}
          keyExtractor={(item) => item.id.toString()}
          renderItem={renderLogItem}
          contentContainerStyle={logs.length === 0 ? styles.listEmpty : undefined}
          ListEmptyComponent={renderEmptyState}
          ListFooterComponent={renderLoadMoreButton}
          refreshControl={
            <RefreshControl refreshing={refreshing} onRefresh={handleRefresh} />
          }
          showsVerticalScrollIndicator={false}
        />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    padding: 16,
    backgroundColor: '#fff',
  },
  title: {
    fontSize: 20,
    fontWeight: '600',
    marginBottom: 16,
  },
  card: {
    marginBottom: 8,
    elevation: 1,
  },
  logHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 8,
  },
  iconContainer: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: '#F5F5F5',
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 12,
  },
  actionType: {
    fontSize: 14,
    fontWeight: '600',
    flex: 1,
  },
  logDetails: {
    paddingLeft: 44,
  },
  detailRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 4,
  },
  detailLabel: {
    fontSize: 12,
    color: '#999',
    marginRight: 8,
  },
  detailValue: {
    fontSize: 12,
    color: '#666',
    flex: 1,
  },
  timestamp: {
    fontSize: 12,
    color: '#999',
    marginLeft: 4,
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  listEmpty: {
    flexGrow: 1,
  },
  emptyContainer: {
    flexGrow: 1,
    justifyContent: 'center',
    alignItems: 'center',
    paddingVertical: 64,
  },
  emptyTitle: {
    fontSize: 16,
    fontWeight: '600',
    marginTop: 16,
    color: '#333',
  },
  emptySubtitle: {
    fontSize: 14,
    color: '#666',
    marginTop: 8,
  },
  loadMoreButton: {
    marginVertical: 16,
    borderColor: '#E0E0E0',
  },
});
