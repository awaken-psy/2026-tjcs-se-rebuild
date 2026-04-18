import { useRouter } from 'expo-router';
import React, { useCallback, useEffect, useState } from 'react';
import {
  ActivityIndicator,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { Button } from 'react-native-paper';
import { getCapsuleStats, CapsuleStats } from '../src/api/capsules';
import MaterialIcons from 'react-native-vector-icons/MaterialIcons';

export default function CapsuleStatsScreen() {
  const router = useRouter();
  const [stats, setStats] = useState<CapsuleStats[]>([]);
  const [totalCapsules, setTotalCapsules] = useState(0);
  const [isLoading, setIsLoading] = useState(false);
  const [refreshing, setRefreshing] = useState(false);

  const fetchStats = useCallback(async () => {
    try {
      const response = await getCapsuleStats();
      setStats(response.items);
      setTotalCapsules(response.total_capsules);
    } catch (error) {
      console.error('Failed to fetch stats:', error);
    }
  }, []);

  const handleRefresh = useCallback(async () => {
    setRefreshing(true);
    await fetchStats();
    setRefreshing(false);
  }, [fetchStats]);

  useEffect(() => {
    setIsLoading(true);
    fetchStats().finally(() => setIsLoading(false));
  }, [fetchStats]);

  const renderStatCard = (item: CapsuleStats) => (
    <View key={item.capsule_id} style={styles.statCard}>
      <View style={styles.statHeader}>
        <Text style={styles.statTitle} numberOfLines={2}>
          {item.title}
        </Text>
        <Text style={styles.statId}>#{item.capsule_id}</Text>
      </View>

      <View style={styles.statGrid}>
        <View style={styles.statItem}>
          <MaterialIcons name="visibility" size={20} color="#2f95dc" />
          <Text style={styles.statLabel}>Views</Text>
          <Text style={styles.statValue}>{item.views_count}</Text>
        </View>

        <View style={styles.statItem}>
          <MaterialIcons name="favorite" size={20} color="#e91e63" />
          <Text style={styles.statLabel}>Likes</Text>
          <Text style={styles.statValue}>{item.likes_count}</Text>
        </View>

        <View style={styles.statItem}>
          <MaterialIcons name="lock-open" size={20} color="#4caf50" />
          <Text style={styles.statLabel}>Unlocks</Text>
          <Text style={styles.statValue}>{item.unlocks_count}</Text>
        </View>
      </View>

      {item.last_viewed_at && (
        <View style={styles.lastViewedContainer}>
          <Text style={styles.lastViewedText}>
            Last viewed: {new Date(item.last_viewed_at).toLocaleString()}
          </Text>
        </View>
      )}
    </View>
  );

  const calculateSummary = () => {
    const totalViews = stats.reduce((sum, item) => sum + item.views_count, 0);
    const totalLikes = stats.reduce((sum, item) => sum + item.likes_count, 0);
    const totalUnlocks = stats.reduce((sum, item) => sum + item.unlocks_count, 0);
    return { totalViews, totalLikes, totalUnlocks };
  };

  const { totalViews, totalLikes, totalUnlocks } = calculateSummary();

  return (
    <ScrollView
      style={styles.container}
      refreshControl={
        <RefreshControl refreshing={refreshing} onRefresh={handleRefresh} />
      }
      contentContainerStyle={styles.contentContainer}
    >
      {/* Summary Card */}
      <View style={styles.summaryCard}>
        <Text style={styles.summaryTitle}>Summary</Text>
        <View style={styles.summaryStats}>
          <View style={styles.summaryItem}>
            <Text style={styles.summaryLabel}>Capsules</Text>
            <Text style={styles.summaryValue}>{totalCapsules}</Text>
          </View>
          <View style={styles.summaryDivider} />
          <View style={styles.summaryItem}>
            <Text style={styles.summaryLabel}>Views</Text>
            <Text style={styles.summaryValue}>{totalViews}</Text>
          </View>
          <View style={styles.summaryDivider} />
          <View style={styles.summaryItem}>
            <Text style={styles.summaryLabel}>Likes</Text>
            <Text style={styles.summaryValue}>{totalLikes}</Text>
          </View>
          <View style={styles.summaryDivider} />
          <View style={styles.summaryItem}>
            <Text style={styles.summaryLabel}>Unlocks</Text>
            <Text style={styles.summaryValue}>{totalUnlocks}</Text>
          </View>
        </View>
      </View>

      {/* Refresh Button */}
      <Button
        mode="contained"
        onPress={handleRefresh}
        loading={refreshing}
        icon="refresh"
        style={styles.refreshButton}
      >
        Refresh
      </Button>

      {/* Individual Capsule Stats */}
      <Text style={styles.sectionTitle}>Individual Capsule Stats</Text>

      {isLoading ? (
        <ActivityIndicator size="large" style={styles.loading} />
      ) : stats.length === 0 ? (
        <View style={styles.empty}>
          <Text style={styles.emptyText}>No statistics available yet</Text>
          <Text style={styles.emptySubtext}>Create your first capsule to see stats!</Text>
        </View>
      ) : (
        <View style={styles.statsList}>{stats.map(renderStatCard)}</View>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
  },
  contentContainer: {
    padding: 16,
  },
  summaryCard: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 16,
    marginBottom: 16,
    elevation: 2,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 2,
  },
  summaryTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#333',
    marginBottom: 12,
  },
  summaryStats: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-end',
  },
  summaryItem: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'flex-end',
  },
  summaryLabel: {
    fontSize: 12,
    color: '#666',
    marginBottom: 4,
  },
  summaryValue: {
    fontSize: 24,
    fontWeight: '700',
    color: '#2f95dc',
  },
  summaryDivider: {
    width: 1,
    height: 40,
    backgroundColor: '#e0e0e0',
  },
  refreshButton: {
    marginBottom: 16,
  },
  sectionTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: '#333',
    marginBottom: 12,
  },
  statsList: {
    gap: 12,
  },
  statCard: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 16,
    elevation: 2,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 2,
  },
  statHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: 12,
  },
  statTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: '#333',
    flex: 1,
    marginRight: 8,
  },
  statId: {
    fontSize: 12,
    color: '#999',
    fontWeight: '500',
  },
  statGrid: {
    flexDirection: 'row',
    justifyContent: 'space-around',
    marginBottom: 12,
  },
  statItem: {
    alignItems: 'center',
  },
  statLabel: {
    fontSize: 12,
    color: '#666',
    marginTop: 4,
  },
  statValue: {
    fontSize: 20,
    fontWeight: '700',
    color: '#333',
    marginTop: 2,
  },
  lastViewedContainer: {
    backgroundColor: '#f5f5f5',
    borderRadius: 8,
    paddingHorizontal: 8,
    paddingVertical: 6,
    alignSelf: 'flex-start',
  },
  lastViewedText: {
    fontSize: 12,
    color: '#666',
  },
  loading: {
    marginTop: 40,
  },
  empty: {
    alignItems: 'center',
    paddingVertical: 60,
  },
  emptyText: {
    fontSize: 18,
    color: '#666',
    marginTop: 16,
  },
  emptySubtext: {
    fontSize: 14,
    color: '#999',
    marginTop: 8,
  },
});
