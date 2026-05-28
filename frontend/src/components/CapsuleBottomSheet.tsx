import React, { useEffect, useCallback, useState } from 'react';
import { View, Text, StyleSheet, ActivityIndicator, TouchableOpacity, Alert, Modal } from 'react-native';
import BottomSheet, { BottomSheetView, BottomSheetScrollView } from '@gorhom/bottom-sheet';
import { Chip } from 'react-native-paper';
import { MaterialIcons } from '@expo/vector-icons';
import * as Location from 'expo-location';
import { useMapStore } from '../stores/mapStore';
import { getCapsuleSummary, CapsuleSummary } from '../api/map';
import { toggleLike } from '../api/likes';
import { createBookmark, deleteBookmark, checkBookmark } from '../api/bookmarks';
import { batchUnlock } from '../api/checkin';
import { wgs84ToGcj02 } from '../utils/coords';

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

  const [isLiked, setIsLiked] = useState(false);
  const [likesCount, setLikesCount] = useState(0);
  const [isBookmarked, setIsBookmarked] = useState(false);
  const [interactionLoading, setInteractionLoading] = useState(false);
  const [showUnlockModal, setShowUnlockModal] = useState(false);
  const [lastGcjPos, setLastGcjPos] = useState<{ lat: number; lng: number; ts: number } | null>(null);

  const getGcjPosition = useCallback(async (): Promise<{ lat: number; lng: number } | null> => {
    // Reuse cached position if less than 10 seconds old
    if (lastGcjPos && Date.now() - lastGcjPos.ts < 10000) {
      return { lat: lastGcjPos.lat, lng: lastGcjPos.lng };
    }
    const { status } = await Location.requestForegroundPermissionsAsync();
    if (status !== 'granted') return null;
    const loc = await Location.getCurrentPositionAsync({}).catch(() => null);
    if (!loc) return null;
    const gcj = wgs84ToGcj02(loc.coords.latitude, loc.coords.longitude);
    setLastGcjPos({ lat: gcj.lat, lng: gcj.lng, ts: Date.now() });
    return gcj;
  }, [lastGcjPos]);
  const [unlockLoading, setUnlockLoading] = useState(false);
  const [unlockCheck, setUnlockCheck] = useState<{ canUnlock: boolean; reason: string } | null>(null);

  const snapPoints = ['35%', '70%'];

  const fetchSummary = useCallback(async () => {
    if (selectedCapsule) {
      setLoading(true);
      try {
        const summary = await getCapsuleSummary(selectedCapsule.id);
        setCapsuleSummary(summary);
        if (summary) {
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
    bottomSheetRef.current?.snapToIndex(1);
  };

  const handleUnlockPress = async () => {
    if (!capsuleSummary) return;
    setShowUnlockModal(true);
    setUnlockLoading(true);
    setUnlockCheck(null);

    try {
      if (capsuleSummary.unlock_type === 'time') {
        const unlockAt = new Date(capsuleSummary.unlock_at!);
        const now = new Date();
        if (now >= unlockAt) {
          setUnlockCheck({ canUnlock: true, reason: '' });
        } else {
          setUnlockCheck({ canUnlock: false, reason: `解锁时间未到，需等待至 ${unlockAt.toLocaleString()}` });
        }
      } else if (capsuleSummary.unlock_type === 'location') {
        const gcj = await getGcjPosition();
        if (!gcj) {
          setUnlockCheck({ canUnlock: false, reason: '无法获取当前位置' });
          return;
        }

        // Calculate distance to capsule
        const capsuleLat = capsuleSummary.latitude || 0;
        const capsuleLng = capsuleSummary.longitude || 0;
        const R = 6371000;
        const dLat = (capsuleLat - gcj.lat) * Math.PI / 180;
        const dLng = (capsuleLng - gcj.lng) * Math.PI / 180;
        const a = Math.sin(dLat / 2) ** 2 + Math.cos(gcj.lat * Math.PI / 180) * Math.cos(capsuleLat * Math.PI / 180) * Math.sin(dLng / 2) ** 2;
        const dist = R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
        const radius = capsuleSummary.geofence_radius || 100;

        if (dist <= radius) {
          setUnlockCheck({ canUnlock: true, reason: `距离 ${Math.round(dist)}m，在 ${radius}m 范围内` });
        } else {
          setUnlockCheck({ canUnlock: false, reason: `距离 ${Math.round(dist)}m，需要进入 ${radius}m 范围内` });
        }
      } else {
        // none type — always unlockable
        setUnlockCheck({ canUnlock: true, reason: '' });
      }
    } catch (error: any) {
      setUnlockCheck({ canUnlock: false, reason: error?.message || '检查解锁条件失败' });
    } finally {
      setUnlockLoading(false);
    }
  };

  const handleConfirmUnlock = async () => {
    if (!capsuleSummary) return;
    setUnlockLoading(true);
    try {
      const gcj = await getGcjPosition();
      if (!gcj) {
        Alert.alert('获取位置失败', '无法获取当前位置，请重试');
        return;
      }
      const result = await batchUnlock([capsuleSummary.id], gcj.lat, gcj.lng);

      if (result.unlocked.length > 0) {
        setShowUnlockModal(false);
        Alert.alert('解锁成功！', `"${capsuleSummary.title}" 已成功解锁`);
        fetchSummary();
      } else if (result.failed.length > 0) {
        Alert.alert('解锁失败', result.failed[0].reason);
      }
    } catch (error: any) {
      console.error('[Unlock] Failed:', error);
      Alert.alert('解锁失败', error?.response?.data?.detail || error?.message || '请重试');
    } finally {
      setUnlockLoading(false);
    }
  };

  if (!selectedCapsule) return null;

  const isUnlocked = capsuleSummary?.status === 'unlocked';
  const unlockTypeLabel = capsuleSummary?.unlock_type === 'time'
    ? '时间解锁'
    : capsuleSummary?.unlock_type === 'location'
      ? '位置解锁'
      : '无限制';

  return (
    <>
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
              <Text style={styles.title}>{capsuleSummary.title}</Text>
              {capsuleSummary.tags && capsuleSummary.tags.length > 0 && (
                <View style={styles.chips}>
                  {capsuleSummary.tags.map((tag: string) => (
                    <Chip key={tag} style={styles.chip}>{tag}</Chip>
                  ))}
                </View>
              )}
              <View style={styles.row}>
                <Chip icon="lock" selected={!isUnlocked} mode="outlined">
                  {isUnlocked ? '已解锁' : '已锁定'}
                </Chip>
                <Chip icon="clock" mode="outlined" style={styles.statusChip}>
                  {unlockTypeLabel}
                </Chip>
              </View>
              {capsuleSummary.created_at && (
                <Text style={styles.date}>
                  创建于 {new Date(capsuleSummary.created_at).toLocaleDateString()}
                </Text>
              )}
              {capsuleSummary.distance_meters !== null && capsuleSummary.distance_meters !== undefined && (
                <Text style={styles.distance}>
                  {capsuleSummary.distance_meters < 1000
                    ? `${Math.round(capsuleSummary.distance_meters)}m 远`
                    : `${(capsuleSummary.distance_meters / 1000).toFixed(1)}km 远`}
                </Text>
              )}

              {/* Interaction Section */}
              <View style={styles.interactionSection}>
                <View style={styles.interactionRow}>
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

                  <TouchableOpacity style={styles.interactionButton} onPress={handleCommentPress}>
                    <MaterialIcons name="chat-bubble-outline" size={24} color="#666" />
                    <Text style={styles.interactionCount}>{capsuleSummary.comments_count}</Text>
                  </TouchableOpacity>
                </View>
              </View>

              {/* Unlock button for locked capsules */}
              {!isUnlocked && (
                <TouchableOpacity
                  style={styles.unlockButton}
                  onPress={handleUnlockPress}
                >
                  <MaterialIcons name="lock-open-variant" size={18} color="#fff" />
                  <Text style={styles.unlockButtonText}>解锁</Text>
                </TouchableOpacity>
              )}

              {/* View details button for unlocked capsules */}
              {isUnlocked && onOpenCapsule && (
                <TouchableOpacity
                  style={styles.openButton}
                  onPress={() => onOpenCapsule(capsuleSummary.id)}
                >
                  <MaterialIcons name="visibility" size={18} color="#fff" />
                  <Text style={styles.openButtonText}>查看详情</Text>
                </TouchableOpacity>
              )}
            </>
          ) : (
            <Text style={styles.error}>加载胶囊信息失败</Text>
          )}
        </BottomSheetScrollView>
      </BottomSheet>

      {/* Unlock Modal */}
      <Modal
        visible={showUnlockModal}
        transparent
        animationType="fade"
        onRequestClose={() => setShowUnlockModal(false)}
      >
        <View style={styles.modalOverlay}>
          <View style={styles.modalContent}>
            <Text style={styles.modalTitle}>解锁条件</Text>

            <View style={styles.modalCondition}>
              <MaterialIcons
                name={capsuleSummary?.unlock_type === 'time' ? 'schedule' : capsuleSummary?.unlock_type === 'location' ? 'location-on' : 'lock-open'}
                size={32}
                color="#2f95dc"
              />
              <Text style={styles.modalConditionText}>
                {capsuleSummary?.unlock_type === 'time'
                  ? `时间解锁 — 需等待指定时间`
                  : capsuleSummary?.unlock_type === 'location'
                    ? `位置解锁 — 需到达指定地点附近`
                    : '无限制 — 可直接解锁'}
              </Text>
            </View>

            {unlockLoading ? (
              <ActivityIndicator size="large" color="#2f95dc" style={styles.modalLoader} />
            ) : unlockCheck ? (
              <Text style={[styles.modalResult, unlockCheck.canUnlock ? styles.modalSuccess : styles.modalFail]}>
                {unlockCheck.canUnlock ? '条件已满足，可以解锁！' : unlockCheck.reason}
              </Text>
            ) : null}

            <View style={styles.modalButtons}>
              {unlockCheck?.canUnlock && (
                <TouchableOpacity
                  style={styles.modalConfirmBtn}
                  onPress={handleConfirmUnlock}
                  disabled={unlockLoading}
                >
                  {unlockLoading ? (
                    <ActivityIndicator size="small" color="#fff" />
                  ) : (
                    <>
                      <MaterialIcons name="lock-open-variant" size={18} color="#fff" />
                      <Text style={styles.modalConfirmText}>确认解锁</Text>
                    </>
                  )}
                </TouchableOpacity>
              )}
              <TouchableOpacity
                style={styles.modalBackBtn}
                onPress={() => setShowUnlockModal(false)}
              >
                <Text style={styles.modalBackText}>返回</Text>
              </TouchableOpacity>
            </View>
          </View>
        </View>
      </Modal>
    </>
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
  unlockButton: {
    backgroundColor: '#FF9800',
    paddingVertical: 12,
    paddingHorizontal: 24,
    borderRadius: 8,
    marginTop: 16,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
  },
  unlockButtonText: { color: '#fff', fontWeight: 'bold', fontSize: 16 },
  openButton: {
    backgroundColor: '#2f95dc',
    paddingVertical: 12,
    paddingHorizontal: 24,
    borderRadius: 8,
    marginTop: 16,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
  },
  openButtonText: { color: '#fff', fontWeight: 'bold', fontSize: 16 },
  // Modal styles
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(0,0,0,0.5)',
    justifyContent: 'center',
    alignItems: 'center',
  },
  modalContent: {
    backgroundColor: '#fff',
    borderRadius: 16,
    padding: 24,
    width: '85%',
    maxWidth: 400,
  },
  modalTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    textAlign: 'center',
    marginBottom: 20,
    color: '#333',
  },
  modalCondition: {
    alignItems: 'center',
    paddingVertical: 16,
    backgroundColor: '#f5f5f5',
    borderRadius: 12,
    marginBottom: 16,
    gap: 8,
  },
  modalConditionText: {
    fontSize: 15,
    color: '#333',
    textAlign: 'center',
  },
  modalLoader: {
    marginVertical: 16,
  },
  modalResult: {
    fontSize: 15,
    textAlign: 'center',
    marginVertical: 12,
    lineHeight: 22,
  },
  modalSuccess: { color: '#4CAF50', fontWeight: '600' },
  modalFail: { color: '#F44336' },
  modalButtons: {
    flexDirection: 'row',
    gap: 12,
    marginTop: 12,
  },
  modalConfirmBtn: {
    flex: 1,
    backgroundColor: '#4CAF50',
    paddingVertical: 12,
    borderRadius: 8,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
  },
  modalConfirmText: { color: '#fff', fontWeight: 'bold', fontSize: 16 },
  modalBackBtn: {
    flex: 1,
    backgroundColor: '#f0f0f0',
    paddingVertical: 12,
    borderRadius: 8,
    alignItems: 'center',
    justifyContent: 'center',
  },
  modalBackText: { color: '#666', fontWeight: '600', fontSize: 16 },
});
