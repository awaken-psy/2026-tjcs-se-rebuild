import React, { useState, useEffect, useCallback } from 'react';
import {
  View,
  Text,
  FlatList,
  TouchableOpacity,
  StyleSheet,
  RefreshControl,
  ActivityIndicator,
  Alert,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useRouter } from 'expo-router';
import { MaterialIcons } from '@expo/vector-icons';
import {
  getFriends,
  getFriendRequests,
  acceptFriendRequest,
  rejectFriendRequest,
  removeFriend,
  Friendship as FriendshipType,
} from '../../src/api/friends';
import { SearchUserModal } from '../../src/components/SearchUserModal';

type TabMode = 'friends' | 'requests';

export default function FriendsScreen() {
  const router = useRouter();
  const [mode, setMode] = useState<TabMode>('friends');
  const [friends, setFriends] = useState<FriendshipType[]>([]);
  const [requests, setRequests] = useState<FriendshipType[]>([]);
  const [loading, setLoading] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [searchModalVisible, setSearchModalVisible] = useState(false);
  const [actionLoading, setActionLoading] = useState<number | null>(null);

  useEffect(() => {
    loadData();
  }, [mode]);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      if (mode === 'friends') {
        const result = await getFriends();
        setFriends(result.items);
      } else {
        const result = await getFriendRequests();
        setRequests(result.items);
      }
    } catch (error) {
      console.error('Failed to load data:', error);
    } finally {
      setLoading(false);
    }
  }, [mode]);

  const onRefresh = useCallback(async () => {
    setRefreshing(true);
    await loadData();
    setRefreshing(false);
  }, [loadData]);

  const handleAccept = async (id: number) => {
    setActionLoading(id);
    try {
      await acceptFriendRequest(id);
      await loadData();
    } catch (error) {
      console.error('Failed to accept request:', error);
      Alert.alert('错误', '接受请求失败，请重试');
    } finally {
      setActionLoading(null);
    }
  };

  const handleReject = async (id: number) => {
    Alert.alert(
      '拒绝好友请求',
      '确定要拒绝这个请求吗？',
      [
        { text: '取消', style: 'cancel' },
        {
          text: '拒绝',
          style: 'destructive',
          onPress: async () => {
            setActionLoading(id);
            try {
              await rejectFriendRequest(id);
              await loadData();
            } catch (error) {
              console.error('Failed to reject request:', error);
              Alert.alert('错误', '拒绝请求失败，请重试');
            } finally {
              setActionLoading(null);
            }
          },
        },
      ]
    );
  };

  const handleRemove = async (friendship: FriendshipType) => {
    const displayName = friendship.user_info?.display_name || '该好友';
    Alert.alert(
      '移除好友',
      `确定要移除 ${displayName} 吗？`,
      [
        { text: '取消', style: 'cancel' },
        {
          text: '移除',
          style: 'destructive',
          onPress: async () => {
            setActionLoading(friendship.id);
            try {
              await removeFriend(friendship.id);
              await loadData();
            } catch (error) {
              console.error('Failed to remove friend:', error);
              Alert.alert('错误', '移除好友失败，请重试');
            } finally {
              setActionLoading(null);
            }
          },
        },
      ]
    );
  };

  const renderFriendCard = ({ item }: { item: FriendshipType }) => (
    <View style={styles.card}>
      <View style={styles.cardContent}>
        <View style={styles.avatarPlaceholder}>
          <MaterialIcons name="person" size={24} color="#999" />
        </View>
        <View style={styles.userInfo}>
          <Text style={styles.name}>{item.user_info?.display_name || '未知用户'}</Text>
        </View>
      </View>
      <View style={styles.actionBtns}>
        <TouchableOpacity
          style={styles.capsuleBtn}
          onPress={() => router.push({
            pathname: '/user-capsules/[userId]',
            params: { userId: String(item.user_info?.id) },
          })}
        >
          <MaterialIcons name="inventory-2" size={16} color="#2f95dc" />
          <Text style={styles.capsuleBtnText}>胶囊</Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.removeBtn}
          onPress={() => handleRemove(item)}
          disabled={actionLoading === item.id}
        >
          {actionLoading === item.id ? (
            <ActivityIndicator size="small" color="#E53935" />
          ) : (
            <Text style={styles.removeBtnText}>移除</Text>
          )}
        </TouchableOpacity>
      </View>
    </View>
  );

  const renderRequestCard = ({ item }: { item: FriendshipType }) => (
    <View style={styles.card}>
      <View style={styles.cardContent}>
        <View style={styles.avatarPlaceholder}>
          <MaterialIcons name="person" size={24} color="#999" />
        </View>
        <View style={styles.userInfo}>
          <Text style={styles.name}>{item.user_info?.display_name || '未知用户'}</Text>
        </View>
      </View>
      <View style={styles.actionBtns}>
        <TouchableOpacity
          style={styles.acceptBtn}
          onPress={() => handleAccept(item.id)}
          disabled={actionLoading === item.id}
        >
          {actionLoading === item.id ? (
            <ActivityIndicator size="small" color="#fff" />
          ) : (
            <Text style={styles.acceptBtnText}>接受</Text>
          )}
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.rejectBtn}
          onPress={() => handleReject(item.id)}
          disabled={actionLoading === item.id}
        >
          <Text style={styles.rejectBtnText}>拒绝</Text>
        </TouchableOpacity>
      </View>
    </View>
  );

  const renderEmptyState = () => (
    <View style={styles.empty}>
      <MaterialIcons
        name={mode === 'friends' ? 'people-outline' : 'mail-outline'}
        size={64}
        color="#ccc"
      />
      <Text style={styles.emptyTitle}>
        {mode === 'friends' ? '暂无好友' : '暂无好友请求'}
      </Text>
      <Text style={styles.emptyText}>
        {mode === 'friends'
          ? '搜索用户添加为好友吧'
          : '当有人向你发送好友请求时，会显示在这里'}
      </Text>
    </View>
  );

  return (
    <SafeAreaView style={styles.container} edges={['bottom']}>
      {/* Segment control */}
      <View style={styles.segmentControl}>
        <TouchableOpacity
          style={[styles.segment, mode === 'friends' && styles.segmentActive]}
          onPress={() => setMode('friends')}
        >
          <Text style={[styles.segmentText, mode === 'friends' && styles.segmentTextActive]}>
            好友
          </Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={[styles.segment, mode === 'requests' && styles.segmentActive]}
          onPress={() => setMode('requests')}
        >
          <Text style={[styles.segmentText, mode === 'requests' && styles.segmentTextActive]}>
            请求 {requests.length > 0 && `(${requests.length})`}
          </Text>
        </TouchableOpacity>
      </View>

      {/* Search button */}
      <TouchableOpacity
        style={styles.searchButton}
        onPress={() => setSearchModalVisible(true)}
      >
        <MaterialIcons name="person-add" size={20} color="#2f95dc" />
        <Text style={styles.searchButtonText}>添加好友</Text>
      </TouchableOpacity>

      {/* List */}
      {loading ? (
        <View style={styles.loadingContainer}>
          <ActivityIndicator size="large" color="#2f95dc" />
        </View>
      ) : (
        <FlatList
          data={mode === 'friends' ? friends : requests}
          keyExtractor={(item) => item.id.toString()}
          renderItem={mode === 'friends' ? renderFriendCard : renderRequestCard}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
          ListEmptyComponent={renderEmptyState}
          contentContainerStyle={styles.listContent}
        />
      )}

      {/* Search User Modal */}
      <SearchUserModal
        visible={searchModalVisible}
        onClose={() => setSearchModalVisible(false)}
        onSuccess={() => {
          setSearchModalVisible(false);
          loadData();
        }}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#fff',
  },
  segmentControl: {
    flexDirection: 'row',
    padding: 16,
    gap: 8,
  },
  segment: {
    flex: 1,
    paddingVertical: 12,
    borderRadius: 8,
    backgroundColor: '#f5f5f5',
    alignItems: 'center',
  },
  segmentActive: {
    backgroundColor: '#2f95dc',
  },
  segmentText: {
    fontSize: 14,
    fontWeight: '600',
    color: '#666',
  },
  segmentTextActive: {
    color: '#fff',
  },
  searchButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    marginHorizontal: 16,
    marginBottom: 12,
    paddingVertical: 12,
    borderRadius: 8,
    backgroundColor: '#f5f5f5',
    gap: 8,
  },
  searchButtonText: {
    fontSize: 14,
    fontWeight: '600',
    color: '#2f95dc',
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  listContent: {
    flexGrow: 1,
  },
  card: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#e0e0e0',
  },
  cardContent: {
    flexDirection: 'row',
    alignItems: 'center',
    flex: 1,
  },
  avatarPlaceholder: {
    width: 48,
    height: 48,
    borderRadius: 24,
    backgroundColor: '#f5f5f5',
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 12,
  },
  userInfo: {
    flex: 1,
  },
  name: {
    fontSize: 16,
    fontWeight: '500',
  },
  actionBtns: {
    flexDirection: 'row',
    gap: 8,
  },
  acceptBtn: {
    backgroundColor: '#2f95dc',
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 8,
    minWidth: 70,
    alignItems: 'center',
  },
  acceptBtnText: {
    color: '#fff',
    fontWeight: '600',
  },
  rejectBtn: {
    backgroundColor: '#E53935',
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 8,
    minWidth: 70,
    alignItems: 'center',
  },
  rejectBtnText: {
    color: '#fff',
    fontWeight: '600',
  },
  removeBtn: {
    backgroundColor: '#f5f5f5',
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 8,
    alignItems: 'center',
  },
  removeBtnText: {
    color: '#E53935',
    fontWeight: '600',
  },
  capsuleBtn: {
    flexDirection: 'row',
    backgroundColor: '#EBF5FF',
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 8,
    alignItems: 'center',
    gap: 4,
  },
  capsuleBtnText: {
    color: '#2f95dc',
    fontWeight: '600',
  },
  empty: {
    padding: 32,
    alignItems: 'center',
    flex: 1,
    justifyContent: 'center',
  },
  emptyTitle: {
    fontSize: 18,
    fontWeight: '600',
    marginBottom: 8,
    marginTop: 16,
  },
  emptyText: {
    fontSize: 14,
    color: '#666',
    textAlign: 'center',
  },
});
