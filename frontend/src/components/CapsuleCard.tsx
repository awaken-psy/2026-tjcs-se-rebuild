import React from 'react';
import { View, Text, StyleSheet, TouchableOpacity } from 'react-native';
import { Card, Checkbox, Chip, useTheme } from 'react-native-paper';
import { MaterialIcons } from 'react-native-vector-icons';
import { Capsule } from '../types';

interface CapsuleCardProps {
  capsule: Capsule;
  onPress?: (capsule: Capsule) => void;
  onDetailPress?: (capsuleId: number) => void;
  deleteMode?: boolean;
  selected?: boolean;
  onToggleSelect?: (capsuleId: number) => void;
}

export function CapsuleCard({
  capsule,
  onPress,
  onDetailPress,
  deleteMode = false,
  selected = false,
  onToggleSelect,
}: CapsuleCardProps) {
  const theme = useTheme();

  const statusLabel = {
    draft: 'Draft',
    pending: 'Pending',
    published: 'Locked',
    unlocked: 'Opened',
  }[capsule.status] || capsule.status;

  const statusColor = capsule.status === 'unlocked' ? '#2f95dc' : '#9E9E9E';

  const handlePress = () => {
    if (deleteMode && onToggleSelect) {
      onToggleSelect(capsule.id);
    } else if (onPress) {
      onPress(capsule);
    }
  };

  const handleDetailPress = (e: any) => {
    e.stopPropagation();
    if (onDetailPress) {
      onDetailPress(capsule.id);
    }
  };

  return (
    <Card
      style={[styles.card, deleteMode && styles.cardInDeleteMode]}
      onPress={handlePress}
      mode="outlined"
    >
      <Card.Content>
        <View style={styles.header}>
          {deleteMode && (
            <Checkbox.Android
              status={selected ? 'checked' : 'unchecked'}
              onPress={handlePress}
              style={styles.checkbox}
            />
          )}
          <Text style={styles.title} numberOfLines={1}>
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
          <Text style={styles.date}>
            {new Date(capsule.created_at).toLocaleDateString()}
          </Text>
          {capsule.unlock_at && (
            <Text style={styles.unlockDate}>
              Unlock: {new Date(capsule.unlock_at).toLocaleDateString()}
            </Text>
          )}
        </View>

        {!deleteMode && onDetailPress && (
          <TouchableOpacity
            style={styles.detailButton}
            onPress={handleDetailPress}
            activeOpacity={0.7}
          >
            <MaterialIcons name="chevron-right" size={24} color="#2f95dc" />
          </TouchableOpacity>
        )}
      </Card.Content>
    </Card>
  );
}

const styles = StyleSheet.create({
  card: { marginHorizontal: 8, marginVertical: 4 },
  cardInDeleteMode: { marginLeft: 0 },
  header: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  checkbox: { marginRight: 8 },
  title: { flex: 1, marginRight: 8, fontSize: 16, fontWeight: 'bold' },
  statusBadge: { paddingHorizontal: 8, paddingVertical: 2, borderRadius: 4 },
  statusText: { color: '#fff', fontSize: 11 },
  chips: { flexDirection: 'row', flexWrap: 'wrap', marginTop: 8 },
  chip: { marginRight: 4, marginBottom: 4 },
  meta: { flexDirection: 'row', marginTop: 8, gap: 16 },
  date: { color: '#666', fontSize: 12 },
  unlockDate: { color: '#888', fontSize: 12 },
  detailButton: {
    position: 'absolute',
    bottom: 12,
    right: 12,
    backgroundColor: '#f0f0f0',
    borderRadius: 20,
    width: 36,
    height: 36,
    justifyContent: 'center',
    alignItems: 'center',
  },
});
