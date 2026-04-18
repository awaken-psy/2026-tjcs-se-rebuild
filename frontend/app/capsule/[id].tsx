import { useRoute } from '@react-navigation/native';
import { useRouter } from 'expo-router';
import React, { useCallback, useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Alert,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { Button, Card, Chip } from 'react-native-paper';
import { MaterialIcons } from '@expo/vector-icons';
import { getCapsule, deleteCapsule } from '../../src/api/capsules';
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
              await deleteCapsule(capsuleId);
              Alert.alert('删除成功', '胶囊已成功删除');
              router.back();
            } catch (error: any) {
              console.error('Failed to delete capsule:', error);
              const errorMsg = error.response?.data?.detail || error.response?.data?.detail?.detail || '删除失败';
              Alert.alert('删除失败', errorMsg);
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
          {/* Title */}
          <Text style={styles.title}>{capsule.title}</Text>

          {/* Status Badge */}
          <View style={[styles.statusBadge, { backgroundColor: statusColor[capsule.status] }]}>
            <Text style={styles.statusText}>{statusLabel[capsule.status]}</Text>
          </View>

          {/* Tags */}
          {capsule.tags && capsule.tags.length > 0 && (
            <View style={styles.tagsContainer}>
              {capsule.tags.map(tag => (
                <Chip key={tag} style={styles.tag} compact mode="outlined">
                  {tag}
                </Chip>
              ))}
            </View>
          )}

          {/* Content */}
          {capsule.content && (
            <View style={styles.section}>
              <Text style={styles.sectionLabel}>内容</Text>
              <Text style={styles.content}>{capsule.content}</Text>
            </View>
          )}

          {/* Location Info */}
          <View style={styles.section}>
            <Text style={styles.sectionLabel}>位置</Text>
            <View style={styles.infoRow}>
              <MaterialIcons name="location-on" size={20} color="#666" />
              <Text style={styles.infoText}>
                {capsule.latitude.toFixed(6)}, {capsule.longitude.toFixed(6)}
              </Text>
            </View>
          </View>

          {/* Visibility */}
          <View style={styles.section}>
            <Text style={styles.sectionLabel}>可见性</Text>
            <View style={styles.infoRow}>
              <MaterialIcons name="visibility" size={20} color="#666" />
              <Text style={styles.infoText}>{visibilityLabel[capsule.visibility]}</Text>
            </View>
          </View>

          {/* Unlock Type */}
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

          {/* Timestamps */}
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

      {/* Action Buttons */}
      <View style={styles.actions}>
        <Button
          mode="contained"
          icon="pencil"
          onPress={handleEdit}
          style={styles.actionButton}
        >
          编辑
        </Button>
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
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  scrollView: {
    flex: 1,
  },
  scrollContent: {
    padding: 16,
    paddingBottom: 32,
  },
  mainCard: {
    elevation: 2,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 2,
  },
  title: {
    fontSize: 24,
    fontWeight: '700',
    color: '#333',
    marginBottom: 12,
  },
  statusBadge: {
    alignSelf: 'flex-start',
    paddingHorizontal: 12,
    paddingVertical: 4,
    borderRadius: 12,
    marginBottom: 12,
  },
  statusText: {
    color: '#fff',
    fontSize: 14,
    fontWeight: '600',
  },
  tagsContainer: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    marginBottom: 16,
  },
  tag: {
    marginRight: 8,
    marginBottom: 8,
  },
  section: {
    marginTop: 16,
    paddingTop: 16,
    borderTopWidth: 1,
    borderTopColor: '#e0e0e0',
  },
  sectionLabel: {
    fontSize: 14,
    fontWeight: '600',
    color: '#666',
    marginBottom: 8,
  },
  content: {
    fontSize: 16,
    color: '#333',
    lineHeight: 24,
  },
  infoRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginTop: 8,
  },
  infoText: {
    fontSize: 14,
    color: '#333',
    marginLeft: 8,
  },
  actions: {
    flexDirection: 'row',
    gap: 12,
    marginTop: 16,
  },
  actionButton: {
    flex: 1,
  },
  deleteButton: {
    borderColor: '#F44336',
  },
  deleteButtonText: {
    color: '#F44336',
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  errorContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 32,
  },
  errorText: {
    fontSize: 16,
    color: '#666',
    textAlign: 'center',
  },
});
