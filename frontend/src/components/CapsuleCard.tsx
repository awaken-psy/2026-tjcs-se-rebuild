import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { Card, Chip, useTheme } from 'react-native-paper';
import { Capsule } from '../types';

interface CapsuleCardProps {
  capsule: Capsule;
  onPress?: (capsule: Capsule) => void;
}

export function CapsuleCard({ capsule, onPress }: CapsuleCardProps) {
  const theme = useTheme();

  const statusLabel = {
    draft: 'Draft',
    pending: 'Pending',
    published: 'Locked',
    unlocked: 'Opened',
  }[capsule.status] || capsule.status;

  const statusColor = capsule.status === 'unlocked' ? '#4CAF50' : '#FF9800';

  return (
    <Card
      style={styles.card}
      onPress={onPress ? () => onPress(capsule) : undefined}
      mode="outlined"
    >
      <Card.Content>
        <View style={styles.header}>
          <Text variant="titleMedium" style={styles.title} numberOfLines={1}>
            {capsule.title}
          </Text>
          <View style={[styles.statusBadge, { backgroundColor: statusColor }]}>
            <Text style={styles.statusText}>{statusLabel}</Text>
          </View>
        </View>

        <View style={styles.chips}>
          {capsule.tags?.map(tag => (
            <Chip key={tag} style={styles.chip} compact>
              {tag}
            </Chip>
          ))}
        </View>

        <View style={styles.meta}>
          <Text variant="bodySmall" style={styles.date}>
            {new Date(capsule.created_at).toLocaleDateString()}
          </Text>
          {capsule.unlock_at && (
            <Text variant="bodySmall" style={styles.unlockDate}>
              Unlock: {new Date(capsule.unlock_at).toLocaleDateString()}
            </Text>
          )}
        </View>
      </Card.Content>
    </Card>
  );
}

const styles = StyleSheet.create({
  card: { marginHorizontal: 8, marginVertical: 4 },
  header: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  title: { flex: 1, marginRight: 8 },
  statusBadge: { paddingHorizontal: 8, paddingVertical: 2, borderRadius: 4 },
  statusText: { color: '#fff', fontSize: 11 },
  chips: { flexDirection: 'row', flexWrap: 'wrap', marginTop: 8 },
  chip: { marginRight: 4, marginBottom: 4 },
  meta: { flexDirection: 'row', marginTop: 8, gap: 16 },
  date: { color: '#666' },
  unlockDate: { color: '#888' },
});
