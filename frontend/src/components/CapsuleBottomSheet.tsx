import React, { useEffect, useCallback, useState } from 'react';
import { View, Text, StyleSheet, ActivityIndicator, TouchableOpacity, Alert } from 'react-native';
import BottomSheet, { BottomSheetView, BottomSheetScrollView } from '@gorhom/bottom-sheet';
import { Chip } from 'react-native-paper';
import { MaterialIcons } from '@expo/vector-icons';
import { useMapStore } from '../stores/mapStore';
import { getCapsuleSummary, CapsuleSummary } from '../api/map';
import { toggleLike } from '../api/likes';
import { createBookmark, deleteBookmark, checkBookmark } from '../api/bookmarks';

interface CapsuleBottomSheetProps {
  bottomSheetRef: React.RefObject<any>;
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

  // Local state for interaction data
  const [isLiked, setIsLiked] = useState(false);
  const [likesCount, setLikesCount] = useState(0);
  const [isBookmarked, setIsBookmarked] = useState(false);
  const [interactionLoading, setInteractionLoading] = useState(false);

  const snapPoints = ['35%', '70%'];

  const fetchSummary = useCallback(async () => {
    if (selectedCapsule) {
      setLoading(true);
      try {
        const summary = await getCapsuleSummary(selectedCapsule.id);
        setCapsuleSummary(summary);
        if (summary) {
          // Initialize interaction state from summary
          setIsLiked(summary.is_liked);
          setLikesCount(summary.likes_count);
          setIsBookmarked(summary.is_bookmarked);
        }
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

  const handleLikePress = async () => {
    if (interactionLoading || !capsuleSummary) return;
    setInteractionLoading(true);
    try {
      const result = await toggleLike(capsuleSummary.id);
      setIsLiked(result.liked);
      setLikesCount(result.likes_count);
    } catch (error) {
      console.error('Failed to toggle like:', error);
    } finally {
      setInteractionLoading(false);
    }
  };

  const handleBookmarkPress = async () => {
    if (interactionLoading || !capsuleSummary) return;
    setInteractionLoading(true);
    try {
      if (isBookmarked) {
        await deleteBookmark(capsuleSummary.id);
        setIsBookmarked(false);
      } else {
        await createBookmark(capsuleSummary.id);
        setIsBookmarked(true);
      }
    } catch (error) {
      console.error('Failed to toggle bookmark:', error);
    } finally {
      setInteractionLoading(false);
    }
  };

  const handleCommentPress = () => {
    // Expand bottom sheet to show comments
    bottomSheetRef.current?.snapToIndex(1);
  };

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
      <BottomSheetScrollView style={styles.content}>
        {isLoading ? (
          <ActivityIndicator size="large" style={styles.loading} />
        ) : capsuleSummary ? (
          <>
            <Text style={styles.title}>
              {capsuleSummary.title}
            </Text>
            {capsuleSummary.tags && capsuleSummary.tags.length > 0 && (
              <View style={styles.chips}>
                {capsuleSummary.tags.map((tag: string) => (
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
              <Text style={styles.date}>
                Created: {new Date(capsuleSummary.created_at).toLocaleDateString()}
              </Text>
            )}
            {capsuleSummary.distance_meters !== null && capsuleSummary.distance_meters !== undefined && (
              <Text style={styles.distance}>
                {capsuleSummary.distance_meters < 1000
                  ? `${Math.round(capsuleSummary.distance_meters)}m away`
                  : `${(capsuleSummary.distance_meters / 1000).toFixed(1)}km away`}
              </Text>
            )}

            {/* Interaction Section */}
            <View style={styles.interactionSection}>
              <View style={styles.interactionRow}>
                {/* Like button */}
                <TouchableOpacity
                  style={styles.interactionButton}
                  onPress={handleLikePress}
                  disabled={interactionLoading}
                >
                  <MaterialIcons
                    name={isLiked ? 'favorite' : 'favorite-border'}
                    size={24}
                    color={isLiked ? '#E53935' : '#666'}
                  />
                  <Text style={styles.interactionCount}>{likesCount}</Text>
                </TouchableOpacity>

                {/* Bookmark button */}
                <TouchableOpacity
                  style={styles.interactionButton}
                  onPress={handleBookmarkPress}
                  disabled={interactionLoading}
                >
                  <MaterialIcons
                    name={isBookmarked ? 'bookmark' : 'bookmark-border'}
                    size={24}
                    color={isBookmarked ? '#2f95dc' : '#666'}
                  />
                </TouchableOpacity>

                {/* Comment button */}
                <TouchableOpacity style={styles.interactionButton} onPress={handleCommentPress}>
                  <MaterialIcons name="chat-bubble-outline" size={24} color="#666" />
                  <Text style={styles.interactionCount}>{capsuleSummary.comments_count}</Text>
                </TouchableOpacity>
              </View>
            </View>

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
      </BottomSheetScrollView>
    </BottomSheet>
  );
}

const styles = StyleSheet.create({
  content: { padding: 16 },
  loading: { marginVertical: 20 },
  title: { marginBottom: 12, fontWeight: 'bold', fontSize: 24 },
  chips: { flexDirection: 'row', marginBottom: 8, flexWrap: 'wrap' },
  chip: { marginRight: 8, marginBottom: 4 },
  row: { flexDirection: 'row', marginBottom: 8, flexWrap: 'wrap' },
  statusChip: { marginLeft: 8 },
  date: { color: '#666', marginTop: 8, fontSize: 12 },
  distance: { color: '#888', marginTop: 4, fontSize: 12 },
  interactionSection: {
    marginTop: 16,
    paddingTop: 16,
    borderTopWidth: 1,
    borderTopColor: '#E0E0E0',
  },
  interactionRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 24,
  },
  interactionButton: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  interactionCount: {
    fontSize: 14,
    color: '#666',
    marginLeft: 4,
  },
  error: { color: '#E53935', textAlign: 'center' },
  openButton: {
    backgroundColor: '#2f95dc',
    paddingVertical: 12,
    paddingHorizontal: 24,
    borderRadius: 8,
    marginTop: 16,
    alignItems: 'center',
  },
  openButtonText: { color: '#fff', fontWeight: 'bold', fontSize: 16 },
});
