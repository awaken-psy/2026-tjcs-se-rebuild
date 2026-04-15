import { View, Text, StyleSheet } from 'react-native';
import { useEffect } from 'react';
import { useAdminStore } from '../../src/stores/adminStore';
import { ActivityIndicator } from 'react-native-paper';

export default function AdminDashboard() {
  const { stats, isLoadingStats, fetchStats } = useAdminStore();

  useEffect(() => {
    fetchStats();
  }, []);

  if (isLoadingStats || !stats) {
    return (
      <View style={styles.container}>
        <ActivityIndicator size="large" />
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <Text style={styles.title}>管理后台</Text>
      <View style={styles.statsGrid}>
        <View style={styles.statCard}>
          <Text style={styles.statNumber}>{stats.total_users}</Text>
          <Text style={styles.statLabel}>总用户数</Text>
        </View>
        <View style={styles.statCard}>
          <Text style={styles.statNumber}>{stats.total_capsules}</Text>
          <Text style={styles.statLabel}>总胶囊数</Text>
        </View>
        <View style={styles.statCard}>
          <Text style={styles.statNumber}>{stats.daily_active_users}</Text>
          <Text style={styles.statLabel}>今日活跃</Text>
        </View>
        <View style={styles.statCard}>
          <Text style={styles.statNumber}>{stats.daily_unlock_events}</Text>
          <Text style={styles.statLabel}>今日解锁</Text>
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: 16, backgroundColor: '#fff' },
  title: { fontSize: 20, fontWeight: '600', marginBottom: 16 },
  statsGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 12 },
  statCard: {
    width: '47%',
    padding: 16,
    backgroundColor: '#f5f5f5',
    borderRadius: 8,
    alignItems: 'center',
  },
  statNumber: { fontSize: 24, fontWeight: '600' },
  statLabel: { fontSize: 12, color: '#666', marginTop: 4 },
});
