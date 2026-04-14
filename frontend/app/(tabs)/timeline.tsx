import React, { useEffect, useState, useCallback } from 'react';
import { View, StyleSheet, ActivityIndicator, Text } from 'react-native';
import { SegmentedButtons } from 'react-native-paper';
import { useFocusEffect } from '@react-navigation/native';

import { listMyCapsules, SortBy } from '../../src/api/capsules';
import { TimelineView } from '../../src/components/TimelineView';
import { Capsule } from '../../src/types';

export default function TimelineScreen() {
  const [sortBy, setSortBy] = useState<SortBy>('created_at');
  const [capsules, setCapsules] = useState<Capsule[]>([]);
  const [isLoading, setIsLoading] = useState(false);

  const fetchCapsules = useCallback(async () => {
    setIsLoading(true);
    try {
      const data = await listMyCapsules({
        sort_by: sortBy,
        page_size: 100,
      });
      // Filter out drafts for timeline view
      setCapsules(data.items.filter(c => c.status !== 'draft'));
    } catch (error) {
      console.error('Failed to fetch capsules:', error);
    } finally {
      setIsLoading(false);
    }
  }, [sortBy]);

  // Re-fetch when screen is focused or sort changes
  useFocusEffect(
    useCallback(() => {
      fetchCapsules();
    }, [fetchCapsules])
  );

  return (
    <View style={styles.container}>
      {/* Sort toggle (per D-19) */}
      <View style={styles.sortBar}>
        <SegmentedButtons
          value={sortBy}
          onValueChange={(value) => setSortBy(value as SortBy)}
          buttons={[
            { value: 'created_at', label: 'Created' },
            { value: 'unlock_at', label: 'Unlock' },
          ]}
          style={styles.segment}
        />
      </View>

      {isLoading ? (
        <ActivityIndicator size="large" style={styles.loading} />
      ) : capsules.length === 0 ? (
        <View style={styles.empty}>
          <Text style={styles.emptyText}>No capsules to show</Text>
        </View>
      ) : (
        <TimelineView
          capsules={capsules}
          sortBy={sortBy}
          onCapsulePress={(capsule) => {
            // Navigate to capsule detail (Phase 7 scope)
            console.log('Capsule pressed:', capsule.id);
          }}
        />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#f5f5f5' },
  sortBar: { padding: 8, backgroundColor: '#fff' },
  segment: { marginBottom: 0 },
  loading: { flex: 1, justifyContent: 'center' },
  empty: { flex: 1, justifyContent: 'center', alignItems: 'center' },
  emptyText: { color: '#999', fontSize: 16 },
});
