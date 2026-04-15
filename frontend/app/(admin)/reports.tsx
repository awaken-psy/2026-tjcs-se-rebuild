import { View, FlatList, StyleSheet, Alert, RefreshControl } from 'react-native';
import { useEffect, useState } from 'react';
import { Card, Button, Dialog, Checkbox, ActivityIndicator, Text } from 'react-native-paper';
import { useAdminStore } from '../../src/stores/adminStore';
import type { Report } from '../../src/types';
import MaterialIcons from '@expo/vector-icons/MaterialIcons';

const REPORT_REASON_LABELS: Record<string, string> = {
  SPAM: '垃圾广告',
  FALSE_INFO: '虚假信息',
  INAPPROPRIATE: '不当内容',
  COPYRIGHT: '侵权内容',
  OTHER: '其他',
};

export default function ReportsScreen() {
  const {
    pendingReports,
    isLoadingReports,
    fetchPendingReports,
    processReport,
  } = useAdminStore();
  const [refreshing, setRefreshing] = useState(false);
  const [dialogVisible, setDialogVisible] = useState(false);
  const [selectedReportId, setSelectedReportId] = useState<number | null>(null);
  const [deleteCapsule, setDeleteCapsule] = useState(false);
  const [warnCreator, setWarnCreator] = useState(false);
  const [banCreator, setBanCreator] = useState(false);

  useEffect(() => {
    fetchPendingReports();
  }, []);

  const handleRefresh = async () => {
    setRefreshing(true);
    await fetchPendingReports();
    setRefreshing(false);
  };

  const handleDismiss = (reportId: number) => {
    Alert.alert('驳回举报', '确定要驳回此举报吗？', [
      { text: '取消', style: 'cancel' },
      {
        text: '确认驳回',
        style: 'destructive',
        onPress: async () => {
          try {
            await processReport(reportId, { action: 'dismiss' });
            Alert.alert('成功', '举报已驳回');
          } catch (error: any) {
            Alert.alert('失败', error.message || '驳回失败，请重试');
          }
        },
      },
    ]);
  };

  const handleOpenProcessDialog = (reportId: number) => {
    setSelectedReportId(reportId);
    setDeleteCapsule(false);
    setWarnCreator(false);
    setBanCreator(false);
    setDialogVisible(true);
  };

  const handleConfirmProcess = async () => {
    if (selectedReportId === null) return;

    if (!deleteCapsule && !warnCreator && !banCreator) {
      Alert.alert('提示', '请至少选择一种处理方式');
      return;
    }

    try {
      await processReport(selectedReportId, {
        action: 'confirm',
        delete_capsule: deleteCapsule,
        warn_creator: warnCreator,
        ban_creator: banCreator,
      });
      setDialogVisible(false);
      Alert.alert('成功', '举报已处理');
    } catch (error: any) {
      Alert.alert('失败', error.message || '处理失败，请重试');
    }
  };

  const renderReportItem = ({ item }: { item: Report }) => (
    <Card style={styles.card}>
      <Card.Content>
        <View style={styles.header}>
          <Text style={styles.capsuleTitle} numberOfLines={1}>
            {item.capsule_title}
          </Text>
        </View>
        <View style={styles.chipContainer}>
          <Text style={[styles.chip, styles.chipText]}>
            {REPORT_REASON_LABELS[item.reason] || item.reason}
          </Text>
        </View>
        <View style={styles.infoRow}>
          <MaterialIcons name="person" size={14} color="#666" />
          <Text style={styles.infoText}>举报人ID: {item.reporter_id}</Text>
        </View>
        <View style={styles.infoRow}>
          <MaterialIcons name="schedule" size={14} color="#666" />
          <Text style={styles.infoText}>
            {new Date(item.created_at).toLocaleString('zh-CN')}
          </Text>
        </View>
        {item.details && (
          <Text style={styles.details} numberOfLines={2}>
            {item.details}
          </Text>
        )}
      </Card.Content>
      <Card.Actions>
        <Button
          mode="outlined"
          onPress={() => handleDismiss(item.id)}
          style={styles.dismissButton}
          textColor="#666"
        >
          驳回
        </Button>
        <Button
          mode="contained"
          onPress={() => handleOpenProcessDialog(item.id)}
          style={styles.processButton}
        >
          处理
        </Button>
      </Card.Actions>
    </Card>
  );

  const renderEmptyState = () => (
    <View style={styles.emptyContainer}>
      <MaterialIcons name="check-circle" size={64} color="#4CAF50" />
      <Text style={styles.emptyTitle}>暂无待处理举报</Text>
      <Text style={styles.emptySubtitle}>所有举报已处理完毕</Text>
    </View>
  );

  return (
    <View style={styles.container}>
      <Text style={styles.title}>举报审核</Text>
      {isLoadingReports && !refreshing ? (
        <View style={styles.loadingContainer}>
          <ActivityIndicator size="large" color="#2f95dc" />
        </View>
      ) : (
        <FlatList
          data={pendingReports}
          keyExtractor={(item) => item.id.toString()}
          renderItem={renderReportItem}
          contentContainerStyle={pendingReports.length === 0 ? styles.listEmpty : undefined}
          ListEmptyComponent={renderEmptyState}
          refreshControl={
            <RefreshControl refreshing={refreshing} onRefresh={handleRefresh} />
          }
          showsVerticalScrollIndicator={false}
        />
      )}

      <Dialog visible={dialogVisible} onDismiss={() => setDialogVisible(false)}>
        <Dialog.Title>处理举报</Dialog.Title>
        <Dialog.Content>
          <View style={styles.checkboxContainer}>
            <Checkbox.Item
              label="删除胶囊"
              status={deleteCapsule ? 'checked' : 'unchecked'}
              onPress={() => setDeleteCapsule(!deleteCapsule)}
              mode="android"
            />
            <Checkbox.Item
              label="警告创建者"
              status={warnCreator ? 'checked' : 'unchecked'}
              onPress={() => setWarnCreator(!warnCreator)}
              mode="android"
            />
            <Checkbox.Item
              label="封禁创建者"
              status={banCreator ? 'checked' : 'unchecked'}
              onPress={() => setBanCreator(!banCreator)}
              mode="android"
            />
          </View>
        </Dialog.Content>
        <Dialog.Actions>
          <Button onPress={() => setDialogVisible(false)}>取消</Button>
          <Button mode="contained" onPress={handleConfirmProcess}>
            确认
          </Button>
        </Dialog.Actions>
      </Dialog>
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
    marginBottom: 12,
    elevation: 2,
  },
  header: {
    marginBottom: 8,
  },
  capsuleTitle: {
    fontSize: 16,
    fontWeight: '600',
    flex: 1,
  },
  chipContainer: {
    marginBottom: 8,
  },
  chip: {
    backgroundColor: '#FFF3E0',
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 4,
    alignSelf: 'flex-start',
  },
  chipText: {
    fontSize: 12,
    color: '#FF9800',
  },
  infoRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 4,
  },
  infoText: {
    fontSize: 12,
    color: '#666',
    marginLeft: 4,
  },
  details: {
    fontSize: 14,
    color: '#666',
    marginTop: 8,
  },
  dismissButton: {
    flex: 1,
    marginRight: 8,
    borderColor: '#E0E0E0',
  },
  processButton: {
    flex: 1,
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
  checkboxContainer: {
    gap: 0,
  },
});
