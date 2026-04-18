import React from 'react';
import { View, FlatList, Text, StyleSheet } from 'react-native';
import { Capsule } from '../types';
import { CapsuleCard } from './CapsuleCard';

interface TimelineItem {
  key: string;
  type: 'date-header' | 'capsule';
  date?: string;
  capsule?: Capsule;
}

interface TimelineViewProps {
  capsules: Capsule[];
  sortBy: 'created_at' | 'unlock_at';
  onCapsulePress?: (capsule: Capsule) => void;
  onDetailPress?: (capsuleId: number) => void;
  deleteMode?: boolean;
  selectedCapsules?: Set<number>;
  onToggleSelect?: (capsuleId: number) => void;
}

function buildTimelineItems(capsules: Capsule[], sortBy: 'created_at' | 'unlock_at'): TimelineItem[] {
  // Sort capsules by selected field, descending (newest first)
  const sorted = [...capsules].sort((a, b) => {
    const dateA = new Date(a[sortBy] || a.created_at).getTime();
    const dateB = new Date(b[sortBy] || b.created_at).getTime();
    return dateB - dateA;
  });

  const items: TimelineItem[] = [];
  let currentDateStr = '';

  for (const capsule of sorted) {
    const dateVal = capsule[sortBy] || capsule.created_at;
    const dateStr = new Date(dateVal).toLocaleDateString();

    if (dateStr !== currentDateStr) {
      items.push({
        key: `date-${dateStr}`,
        type: 'date-header',
        date: dateStr,
      });
      currentDateStr = dateStr;
    }

    items.push({
      key: `capsule-${capsule.id}`,
      type: 'capsule',
      capsule,
    });
  }

  return items;
}

export function TimelineView({
  capsules,
  sortBy,
  onCapsulePress,
  onDetailPress,
  deleteMode = false,
  selectedCapsules = new Set(),
  onToggleSelect,
}: TimelineViewProps) {
  const items = buildTimelineItems(capsules, sortBy);

  const renderItem = ({ item }: { item: TimelineItem }) => {
    if (item.type === 'date-header') {
      return (
        <View style={styles.dateHeader}>
          <View style={styles.timelineLine} />
          <View style={styles.dateBadge}>
            <Text style={styles.dateText}>{item.date}</Text>
          </View>
          <View style={styles.timelineLine} />
        </View>
      );
    }

    return (
      <View style={[styles.capsuleRow, deleteMode && styles.capsuleRowInDeleteMode]}>
        {deleteMode && (
          <View style={styles.checkboxContainer}>
            <CapsuleCard
              capsule={item.capsule!}
              deleteMode={deleteMode}
              selected={selectedCapsules.has(item.capsule!.id)}
              onToggleSelect={onToggleSelect}
              onPress={undefined}
            />
          </View>
        )}
        <View style={[styles.timelineLeft, deleteMode && styles.timelineLeftHidden]}>
          <View style={styles.timelineDot} />
          <View style={styles.timelineDotLine} />
        </View>
        <View style={[styles.capsuleContent, deleteMode && styles.capsuleContentInDeleteMode]}>
          {!deleteMode && (
            <CapsuleCard
              capsule={item.capsule!}
              onPress={onCapsulePress}
              onDetailPress={onDetailPress}
            />
          )}
        </View>
      </View>
    );
  };

  if (items.length === 0) {
    return (
      <View style={styles.empty}>
        <Text style={styles.emptyText}>No capsules yet</Text>
      </View>
    );
  }

  return (
    <FlatList
      data={items}
      keyExtractor={(item) => item.key}
      renderItem={renderItem}
      contentContainerStyle={styles.list}
    />
  );
}

const styles = StyleSheet.create({
  list: { paddingBottom: 16 },
  dateHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 12,
    paddingHorizontal: 16,
  },
  timelineLine: { flex: 1, height: 1, backgroundColor: '#ddd' },
  dateBadge: {
    backgroundColor: '#2f95dc',
    paddingHorizontal: 12,
    paddingVertical: 4,
    borderRadius: 12,
    marginHorizontal: 8,
  },
  dateText: { color: '#fff', fontSize: 12 },
  capsuleRow: {
    flexDirection: 'row',
    paddingRight: 8,
  },
  capsuleRowInDeleteMode: {
    paddingLeft: 8,
  },
  timelineLeft: {
    width: 32,
    alignItems: 'center',
  },
  timelineLeftHidden: {
    width: 0,
    opacity: 0,
  },
  timelineDot: {
    width: 10,
    height: 10,
    borderRadius: 5,
    backgroundColor: '#2f95dc',
  },
  timelineDotLine: {
    width: 2,
    flex: 1,
    backgroundColor: '#ddd',
  },
  capsuleContent: { flex: 1, paddingBottom: 4 },
  capsuleContentInDeleteMode: {
    display: 'none',
  },
  checkboxContainer: {
    flex: 1,
    marginLeft: 8,
  },
  empty: { flex: 1, justifyContent: 'center', alignItems: 'center' },
  emptyText: { color: '#999', fontSize: 16 },
});
