import React, { useEffect, useCallback } from 'react';
import { View, Text, StyleSheet, ActivityIndicator, TouchableOpacity } from 'react-native';
import BottomSheet, { BottomSheetView } from '@gorhom/bottom-sheet';
import { useMapStore } from '../stores/mapStore';
import { getCapsuleSummary } from '../api/map';
import { Chip } from 'react-native-paper';

interface CapsuleBottomSheetProps {
  bottomSheetRef: React.RefObject<BottomSheet>;
  onOpenCapsule?: (capsuleId: number) => void;
}

export function CapsuleBottomSheet({ bottomSheetRef, onOpenCapsule }: CapsuleBottomSheetProps) {
  const {
    selectedCapsule,
    capsuleSummary,
    setCapsuleSummary,
    setLoading,
    isLoading,
    clearSelection
  } = useMapStore();

  const snapPoints = ['25%', '50%'];

  const fetchSummary = useCallback(async () => {
    if (selectedCapsule) {
      setLoading(true);
      try {
        const summary = await getCapsuleSummary(selectedCapsule.id);
        setCapsuleSummary(summary);
      } catch {
        setCapsuleSummary(null);
      } finally {
        setLoading(false);
      }
    }
  }, [selectedCapsule?.id]);

  useEffect(() => {
    fetchSummary();
  }, [fetchSummary]);

  const handleClose = useCallback(() => {
    clearSelection();
  }, [clearSelection]);

  if (!selectedCapsule) return null;

  const isUnlocked = capsuleSummary?.status === 'unlocked';
  const unlockTypeLabel = capsuleSummary?.unlock_type === 'time'
    ? 'Time'
    : capsuleSummary?.unlock_type === 'location'
      ? 'Location'
      : 'Free';

  return (
    <BottomSheet
      ref={bottomSheetRef}
      snapPoints={snapPoints}
      enablePanDownToClose
      onClose={handleClose}
      index={0}
    >
      <BottomSheetView style={styles.content}>
        {isLoading ? (
          <ActivityIndicator size="large" style={styles.loading} />
        ) : capsuleSummary ? (
          <>
            <Text variant="titleLarge" style={styles.title}>
              {capsuleSummary.title}
            </Text>
            {capsuleSummary.tags && capsuleSummary.tags.length > 0 && (
              <View style={styles.chips}>
                {capsuleSummary.tags.map(tag => (
                  <Chip key={tag} style={styles.chip}>{tag}</Chip>
                ))}
              </View>
            )}
            <View style={styles.row}>
              <Chip icon="lock" selected={!isUnlocked} mode="outlined">
                {isUnlocked ? 'Opened' : 'Locked'}
              </Chip>
              <Chip icon="clock" mode="outlined" style={styles.statusChip}>
                {unlockTypeLabel}
              </Chip>
            </View>
            {capsuleSummary.created_at && (
              <Text variant="bodySmall" style={styles.date}>
                Created: {new Date(capsuleSummary.created_at).toLocaleDateString()}
              </Text>
            )}
            {capsuleSummary.distance_meters !== null && capsuleSummary.distance_meters !== undefined && (
              <Text variant="bodySmall" style={styles.distance}>
                {capsuleSummary.distance_meters < 1000
                  ? `${Math.round(capsuleSummary.distance_meters)}m away`
                  : `${(capsuleSummary.distance_meters / 1000).toFixed(1)}km away`}
              </Text>
            )}
            {isUnlocked && onOpenCapsule && (
              <TouchableOpacity
                style={styles.openButton}
                onPress={() => onOpenCapsule(capsuleSummary.id)}
              >
                <Text style={styles.openButtonText}>Open Capsule</Text>
              </TouchableOpacity>
            )}
          </>
        ) : (
          <Text style={styles.error}>Failed to load capsule info</Text>
        )}
      </BottomSheetView>
    </BottomSheet>
  );
}

const styles = StyleSheet.create({
  content: { padding: 16 },
  loading: { marginVertical: 20 },
  title: { marginBottom: 12, fontWeight: '600' },
  chips: { flexDirection: 'row', marginBottom: 8, flexWrap: 'wrap' },
  chip: { marginRight: 8, marginBottom: 4 },
  row: { flexDirection: 'row', marginBottom: 8, flexWrap: 'wrap' },
  statusChip: { marginLeft: 8 },
  date: { color: '#666', marginTop: 8 },
  distance: { color: '#888', marginTop: 4 },
  error: { color: '#d32f2f', textAlign: 'center' },
  openButton: {
    backgroundColor: '#2196F3',
    paddingVertical: 12,
    paddingHorizontal: 24,
    borderRadius: 8,
    marginTop: 16,
    alignItems: 'center',
  },
  openButtonText: { color: '#fff', fontWeight: '600', fontSize: 16 },
});
