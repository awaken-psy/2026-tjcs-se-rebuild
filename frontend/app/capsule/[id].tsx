import { useRoute } from '@react-navigation/native';
import { useRouter } from 'expo-router';
import React, { useCallback, useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Alert,
  Modal,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import { Button, Card, Chip } from 'react-native-paper';
import { MaterialIcons } from '@expo/vector-icons';
import { getCapsule } from '../../src/api/capsules';
import { checkBookmark, createBookmark, deleteBookmark } from '../../src/api/bookmarks';
import { createReport, ReportReason } from '../../src/api/reports';
import { SocialActions } from '../../src/components/SocialActions';
import { CommentSection } from '../../src/components/CommentSection';
import { MediaViewer } from '../../src/components/MediaViewer';
import { UnlockSection } from '../../src/components/UnlockSection';
import { useAuth } from '../../src/hooks/useAuth';
import { Capsule } from '../../src/types';

export default function CapsuleDetailScreen() {
  const route = useRoute();
  const router = useRouter();
  const { user } = useAuth();
  const capsuleId = Number((route.params as any)?.id);

  const [capsule, setCapsule] = useState<Capsule | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isLiked, setIsLiked] = useState(false);
  const [likesCount, setLikesCount] = useState(0);
  const [isBookmarked, setIsBookmarked] = useState(false);
  const [reportVisible, setReportVisible] = useState(false);
  const [reportReason, setReportReason] = useState<ReportReason | null>(null);
  const [reportDetails, setReportDetails] = useState('');
  const [reportSubmitting, setReportSubmitting] = useState(false);

  const fetchCapsule = useCallback(async () => {
    if (!capsuleId) {
      setError('Invalid capsule ID');
      setIsLoading(false);
      return;
    }

    try {
      setIsLoading(true);
      setError(null);
      const data = await getCapsule(capsuleId);
      setCapsule(data);
      setLikesCount(data.likes_count || 0);
    } catch (err: any) {
      console.error('Failed to fetch capsule:', err);
      setError(err.response?.data?.detail || 'Failed to load capsule');
    } finally {
      setIsLoading(false);
    }
  }, [capsuleId]);

  useEffect(() => {
    fetchCapsule();
  }, [fetchCapsule]);

  useEffect(() => {
    if (capsuleId) {
      checkBookmark(capsuleId)
        .then(res => setIsBookmarked(res.bookmarked))
        .catch(() => {});
    }
  }, [capsuleId]);

  const handleBookmarkToggle = useCallback(async () => {
    try {
      if (isBookmarked) {
        await deleteBookmark(capsuleId);
        setIsBookmarked(false);
      } else {
        await createBookmark(capsuleId);
        setIsBookmarked(true);
      }
    } catch (error) {
      console.error('Failed to toggle bookmark:', error);
    }
  }, [isBookmarked, capsuleId]);

  const handleDelete = useCallback(async () => {
    if (!capsule) return;

    Alert.alert(
      '确认删除',
      '确定要删除这个胶囊吗？此操作不可恢复。',
      [
        { text: '取消', style: 'cancel' },
        {
          text: '删除',
          style: 'destructive',
          onPress: async () => {
            try {
              const { deleteCapsule } = require('../../src/api/capsules');
              await deleteCapsule(capsuleId);
              Alert.alert('删除成功', '胶囊已成功删除');
              router.back();
            } catch (error: any) {
              console.error('Failed to delete capsule:', error);
              Alert.alert('删除失败', error.response?.data?.detail || '删除失败');
            }
          },
        },
      ]
    );
  }, [capsule, capsuleId, router]);

  const handleEdit = useCallback(() => {
    router.push({
      pathname: '/create-capsule',
      params: { capsuleId: String(capsuleId) },
    });
  }, [capsuleId, router]);

  const handleReport = useCallback(async () => {
    if (!reportReason) return;
    if (reportReason === 'OTHER' && !reportDetails.trim()) {
      Alert.alert('提示', '请填写详细说明');
      return;
    }
    try {
      setReportSubmitting(true);
      await createReport({
        capsule_id: capsuleId,
        reason: reportReason,
        details: reportDetails.trim() || undefined,
      });
      Alert.alert('感谢反馈', '你的举报已提交，我们会尽快处理');
      setReportVisible(false);
      setReportReason(null);
      setReportDetails('');
    } catch (err: any) {
      Alert.alert('举报失败', err.response?.data?.detail || '请稍后重试');
    } finally {
      setReportSubmitting(false);
    }
  }, [reportReason, reportDetails, capsuleId]);

  const statusLabel = {
    draft: '草稿',
    pending: '待审核',
    published: '已锁定',
    unlocked: '已开启',
  };

  const statusColor = {
    draft: '#9E9E9E',
    pending: '#FF9800',
    published: '#F44336',
    unlocked: '#2f95dc',
  };

  const visibilityLabel = {
    private: '私有',
    friends: '好友可见',
    public: '公开',
  };

  const unlockTypeLabel = {
    time: '时间解锁',
    location: '位置解锁',
    none: '立即解锁',
  };

  const isOwner = !!user && !!capsule && Number(user.id) === Number(capsule.creator_id);
  const canEdit = isOwner && capsule.status !== 'unlocked';

  if (isLoading) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color="#2f95dc" />
      </View>
    );
  }

  if (error || !capsule) {
    return (
      <View style={styles.errorContainer}>
        <Text style={styles.errorText}>{error || '胶囊不存在'}</Text>
      </View>
    );
  }

  return (
    <ScrollView style={styles.scrollView} contentContainerStyle={styles.scrollContent}>
      {/* Main Card */}
      <Card style={styles.mainCard}>
        <Card.Content>
          <Text style={styles.title}>{capsule.title}</Text>

          <View style={[styles.statusBadge, { backgroundColor: statusColor[capsule.status] }]}>
            <Text style={styles.statusText}>{statusLabel[capsule.status]}</Text>
          </View>

          {capsule.tags && capsule.tags.length > 0 && (
            <View style={styles.tagsContainer}>
              {capsule.tags.map(tag => (
                <Chip key={tag} style={styles.tag} compact mode="outlined">
                  {tag}
                </Chip>
              ))}
            </View>
          )}

          {capsule.content && (
            <View style={styles.section}>
              <Text style={styles.sectionLabel}>内容</Text>
              <Text style={styles.content}>{capsule.content}</Text>
            </View>
          )}

          {/* Media gallery */}
          <View style={styles.section}>
            <Text style={styles.sectionLabel}>图片</Text>
            <MediaViewer capsuleId={capsuleId} />
          </View>

          <View style={styles.section}>
            <Text style={styles.sectionLabel}>位置</Text>
            <View style={styles.infoRow}>
              <MaterialIcons name="location-on" size={20} color="#666" />
              <Text style={styles.infoText}>
                {capsule.latitude.toFixed(6)}, {capsule.longitude.toFixed(6)}
              </Text>
            </View>
          </View>

          <View style={styles.section}>
            <Text style={styles.sectionLabel}>可见性</Text>
            <View style={styles.infoRow}>
              <MaterialIcons name="visibility" size={20} color="#666" />
              <Text style={styles.infoText}>{visibilityLabel[capsule.visibility]}</Text>
            </View>
          </View>

          <View style={styles.section}>
            <Text style={styles.sectionLabel}>解锁方式</Text>
            <View style={styles.infoRow}>
              <MaterialIcons name="lock-open" size={20} color="#666" />
              <Text style={styles.infoText}>{unlockTypeLabel[capsule.unlock_type]}</Text>
            </View>
            {capsule.unlock_at && (
              <View style={styles.infoRow}>
                <MaterialIcons name="schedule" size={20} color="#666" />
                <Text style={styles.infoText}>
                  {new Date(capsule.unlock_at).toLocaleString()}
                </Text>
              </View>
            )}
          </View>

          {/* Unlock action */}
          <UnlockSection capsule={capsule} onUnlocked={fetchCapsule} />

          {/* Stats */}
          <View style={styles.section}>
            <Text style={styles.sectionLabel}>统计</Text>
            <View style={styles.statsRow}>
              <View style={styles.statItem}>
                <MaterialIcons name="visibility" size={18} color="#666" />
                <Text style={styles.statText}>{capsule.views_count || 0} 查看</Text>
              </View>
              <View style={styles.statItem}>
                <MaterialIcons name="favorite" size={18} color="#666" />
                <Text style={styles.statText}>{capsule.likes_count || 0} 点赞</Text>
              </View>
              <View style={styles.statItem}>
                <MaterialIcons name="lock-open" size={18} color="#666" />
                <Text style={styles.statText}>{capsule.unlocks_count || 0} 解锁</Text>
              </View>
            </View>
          </View>

          <View style={styles.section}>
            <Text style={styles.sectionLabel}>时间信息</Text>
            <View style={styles.infoRow}>
              <MaterialIcons name="create" size={20} color="#666" />
              <Text style={styles.infoText}>
                创建于 {new Date(capsule.created_at).toLocaleString()}
              </Text>
            </View>
            {capsule.updated_at && (
              <View style={styles.infoRow}>
                <MaterialIcons name="update" size={20} color="#666" />
                <Text style={styles.infoText}>
                  更新于 {new Date(capsule.updated_at).toLocaleString()}
                </Text>
              </View>
            )}
          </View>
        </Card.Content>
      </Card>

      {/* Social Actions */}
      <SocialActions
        capsule={capsule}
        isLiked={isLiked}
        likesCount={likesCount}
        isBookmarked={isBookmarked}
        onCommentPress={() => {}}
        onReportPress={() => setReportVisible(true)}
        onBookmarkToggle={handleBookmarkToggle}
        onLikeChange={(liked, count) => {
          setIsLiked(liked);
          setLikesCount(count);
        }}
      />

      {/* Comments */}
      <CommentSection capsuleId={capsuleId} />

      {/* Owner Actions */}
      {isOwner && (
        <View style={styles.actions}>
          {canEdit && (
            <Button
              mode="contained"
              icon="pencil"
              onPress={handleEdit}
              style={styles.actionButton}
            >
              编辑
            </Button>
          )}
          <Button
            mode="outlined"
            icon="delete"
            onPress={handleDelete}
            style={[styles.actionButton, styles.deleteButton]}
            labelStyle={styles.deleteButtonText}
          >
            删除
          </Button>
        </View>
      )}

      {/* Report Modal */}
      <ReportModal
        visible={reportVisible}
        onClose={() => { setReportVisible(false); setReportReason(null); setReportDetails(''); }}
        onSubmit={handleReport}
        reason={reportReason}
        setReason={setReportReason}
        details={reportDetails}
        setDetails={setReportDetails}
        submitting={reportSubmitting}
      />
    </ScrollView>
  );
}

const REPORT_REASONS: { value: ReportReason; label: string }[] = [
  { value: 'SPAM', label: '垃圾广告' },
  { value: 'FALSE_INFO', label: '虚假信息' },
  { value: 'INAPPROPRIATE', label: '不当内容' },
  { value: 'COPYRIGHT', label: '侵权内容' },
  { value: 'OTHER', label: '其他' },
];

function ReportModal({
  visible,
  onClose,
  onSubmit,
  reason,
  setReason,
  details,
  setDetails,
  submitting,
}: {
  visible: boolean;
  onClose: () => void;
  onSubmit: () => void;
  reason: ReportReason | null;
  setReason: (r: ReportReason | null) => void;
  details: string;
  setDetails: (d: string) => void;
  submitting: boolean;
}) {
  return (
    <Modal visible={visible} animationType="slide" transparent onRequestClose={onClose}>
      <View style={reportStyles.overlay}>
        <View style={reportStyles.sheet}>
          <View style={reportStyles.header}>
            <Text style={reportStyles.title}>举报胶囊</Text>
            <TouchableOpacity onPress={onClose}>
              <MaterialIcons name="close" size={24} color="#666" />
            </TouchableOpacity>
          </View>

          <Text style={reportStyles.label}>选择举报原因</Text>
          {REPORT_REASONS.map(r => (
            <TouchableOpacity
              key={r.value}
              style={[reportStyles.option, reason === r.value && reportStyles.optionSelected]}
              onPress={() => setReason(r.value)}
            >
              <Text style={[reportStyles.optionText, reason === r.value && reportStyles.optionTextSelected]}>
                {r.label}
              </Text>
            </TouchableOpacity>
          ))}

          {reason === 'OTHER' && (
            <TextInput
              style={reportStyles.input}
              placeholder="请详细描述举报原因"
              value={details}
              onChangeText={setDetails}
              multiline
              maxLength={500}
            />
          )}

          <Button
            mode="contained"
            onPress={onSubmit}
            loading={submitting}
            disabled={!reason || submitting}
            style={reportStyles.submitBtn}
          >
            提交举报
          </Button>
        </View>
      </View>
    </Modal>
  );
}

const reportStyles = StyleSheet.create({
  overlay: { flex: 1, justifyContent: 'flex-end', backgroundColor: 'rgba(0,0,0,0.4)' },
  sheet: {
    backgroundColor: '#fff',
    borderTopLeftRadius: 16,
    borderTopRightRadius: 16,
    padding: 20,
    maxHeight: '80%',
  },
  header: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 },
  title: { fontSize: 18, fontWeight: '700', color: '#333' },
  label: { fontSize: 14, fontWeight: '600', color: '#666', marginBottom: 10 },
  option: {
    paddingVertical: 12,
    paddingHorizontal: 16,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#e0e0e0',
    marginBottom: 8,
  },
  optionSelected: { borderColor: '#2f95dc', backgroundColor: '#EBF5FF' },
  optionText: { fontSize: 15, color: '#333' },
  optionTextSelected: { color: '#2f95dc', fontWeight: '600' },
  input: {
    borderWidth: 1,
    borderColor: '#e0e0e0',
    borderRadius: 8,
    padding: 12,
    fontSize: 14,
    minHeight: 80,
    textAlignVertical: 'top',
    marginBottom: 16,
  },
  submitBtn: { marginTop: 8 },
});

const styles = StyleSheet.create({
  scrollView: { flex: 1 },
  scrollContent: { padding: 16, paddingBottom: 32 },
  mainCard: {
    elevation: 2,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 2,
  },
  title: { fontSize: 24, fontWeight: '700', color: '#333', marginBottom: 12 },
  statusBadge: {
    alignSelf: 'flex-start',
    paddingHorizontal: 12,
    paddingVertical: 4,
    borderRadius: 12,
    marginBottom: 12,
  },
  statusText: { color: '#fff', fontSize: 14, fontWeight: '600' },
  tagsContainer: { flexDirection: 'row', flexWrap: 'wrap', marginBottom: 16 },
  tag: { marginRight: 8, marginBottom: 8 },
  section: {
    marginTop: 16,
    paddingTop: 16,
    borderTopWidth: 1,
    borderTopColor: '#e0e0e0',
  },
  sectionLabel: { fontSize: 14, fontWeight: '600', color: '#666', marginBottom: 8 },
  content: { fontSize: 16, color: '#333', lineHeight: 24 },
  infoRow: { flexDirection: 'row', alignItems: 'center', marginTop: 8 },
  infoText: { fontSize: 14, color: '#333', marginLeft: 8 },
  statsRow: {
    flexDirection: 'row',
    justifyContent: 'space-around',
    marginTop: 8,
  },
  statItem: { flexDirection: 'row', alignItems: 'center', gap: 4 },
  statText: { fontSize: 13, color: '#666' },
  actions: { flexDirection: 'row', gap: 12, marginTop: 16 },
  actionButton: { flex: 1 },
  deleteButton: { borderColor: '#F44336' },
  deleteButtonText: { color: '#F44336' },
  loadingContainer: { flex: 1, justifyContent: 'center', alignItems: 'center' },
  errorContainer: { flex: 1, justifyContent: 'center', alignItems: 'center', padding: 32 },
  errorText: { fontSize: 16, color: '#666', textAlign: 'center' },
});
