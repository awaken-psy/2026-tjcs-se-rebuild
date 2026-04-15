import { View, Text, StyleSheet } from 'react-native';
import { useEffect } from 'react';
import { useRouter } from 'expo-router';
import { useAdminStore } from '../../src/stores/adminStore';
import { ActivityIndicator, Button } from 'react-native-paper';
import MaterialIcons from '@expo/vector-icons/MaterialIcons';

export default function AdminDashboard() {
  const { stats, isLoadingStats, fetchStats } = useAdminStore();
  const router = useRouter();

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
          <MaterialIcons name="people" size={24} color="#2f95dc" />
          <Text style={styles.statNumber}>{stats.total_users}</Text>
          <Text style={styles.statLabel}>总用户数</Text>
        </View>
        <View style={styles.statCard}>
          <MaterialIcons name="inventory-2" size={24} color="#2f95dc" />
          <Text style={styles.statNumber}>{stats.total_capsules}</Text>
          <Text style={styles.statLabel}>总胶囊数</Text>
        </View>
        <View style={styles.statCard}>
          <MaterialIcons name="trending-up" size={24} color="#4CAF50" />
          <Text style={styles.statNumber}>{stats.daily_active_users}</Text>
          <Text style={styles.statLabel}>今日活跃</Text>
        </View>
        <View style={styles.statCard}>
          <MaterialIcons name="lock-open" size={24} color="#FF9800" />
          <Text style={styles.statNumber}>{stats.daily_unlock_events}</Text>
          <Text style={styles.statLabel}>今日解锁</Text>
        </View>
      </View>
      <View style={styles.navButtons}>
        <Button
          mode="contained"
          onPress={() => router.push('/(admin)/reports')}
          style={styles.navButton}
          icon="flag"
        >
          举报审核
        </Button>
        <Button
          mode="contained"
          onPress={() => router.push('/(admin)/users')}
          style={styles.navButton}
          icon="account-group"
        >
          用户管理
        </Button>
        <Button
          mode="outlined"
          onPress={() => router.push('/(admin)/logs')}
          style={styles.navButton}
          icon="history"
        >
          操作日志
        </Button>
      </View>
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
  statsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 12,
    marginBottom: 24,
  },
  statCard: {
    width: '47%',
    padding: 16,
    backgroundColor: '#f5f5f5',
    borderRadius: 8,
    alignItems: 'center',
    gap: 4,
  },
  statNumber: {
    fontSize: 24,
    fontWeight: '600',
  },
  statLabel: {
    fontSize: 12,
    color: '#666',
  },
  navButtons: {
    gap: 12,
  },
  navButton: {
    paddingVertical: 4,
  },
});
