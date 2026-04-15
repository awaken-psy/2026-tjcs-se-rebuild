import { View, FlatList, StyleSheet, Alert, RefreshControl } from 'react-native';
import { useEffect, useState } from 'react';
import { TextInput, Card, Button, Chip, ActivityIndicator, Text } from 'react-native-paper';
import { useAdminStore } from '../../src/stores/adminStore';
import type { AdminUser } from '../../src/types/admin';
import MaterialIcons from '@expo/vector-icons/MaterialIcons';

export default function UsersScreen() {
  const { users, isLoadingUsers, searchUsers, banUser, unbanUser } = useAdminStore();
  const [searchQuery, setSearchQuery] = useState('');
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    searchUsers();
  }, []);

  const handleRefresh = async () => {
    setRefreshing(true);
    await searchUsers(searchQuery || undefined);
    setRefreshing(false);
  };

  const handleSearch = () => {
    searchUsers(searchQuery || undefined);
  };

  const handleBan = (userId: number, displayName: string) => {
    Alert.alert(
      '封禁用户',
      `确定要封禁用户 ${displayName || '未知'} 吗？封禁后用户将无法登录。`,
      [
        { text: '取消', style: 'cancel' },
        {
          text: '确认封禁',
          style: 'destructive',
          onPress: async () => {
            try {
              await banUser(userId);
              Alert.alert('成功', '用户已封禁');
            } catch (error: any) {
              Alert.alert('失败', error.message || '封禁失败，请重试');
            }
          },
        },
      ]
    );
  };

  const handleUnban = (userId: number, displayName: string) => {
    Alert.alert(
      '解封用户',
      `确定要解封用户 ${displayName || '未知'} 吗？解封后用户可正常登录。`,
      [
        { text: '取消', style: 'cancel' },
        {
          text: '确认解封',
          onPress: async () => {
            try {
              await unbanUser(userId);
              Alert.alert('成功', '用户已解封');
            } catch (error: any) {
              Alert.alert('失败', error.message || '解封失败，请重试');
            }
          },
        },
      ]
    );
  };

  const renderUserItem = ({ item }: { item: AdminUser }) => (
    <Card style={styles.card}>
      <Card.Content>
        <View style={styles.userInfo}>
          <View style={styles.avatar}>
            <MaterialIcons name="person" size={32} color="#2f95dc" />
          </View>
          <View style={styles.userDetails}>
            <Text style={styles.displayName}>
              {item.display_name || '未设置昵称'}
            </Text>
            <Text style={styles.email}>{item.email}</Text>
            <View style={styles.metaInfo}>
              <Text style={styles.metaText}>ID: {item.id}</Text>
              {item.phone && (
                <Text style={styles.metaText}>手机: {item.phone}</Text>
              )}
            </View>
            <Text style={styles.createdAt}>
              注册于 {new Date(item.created_at).toLocaleDateString('zh-CN')}
            </Text>
          </View>
        </View>
        <View style={styles.statusContainer}>
          <Chip
            icon={item.is_active ? 'check-circle' : 'cancel'}
            textStyle={[
              styles.statusText,
              { color: item.is_active ? '#4CAF50' : '#E53935' },
            ]}
            style={[
              styles.statusChip,
              { backgroundColor: item.is_active ? '#E8F5E9' : '#FFEBEE' },
            ]}
          >
            {item.is_active ? '正常' : '已封禁'}
          </Chip>
        </View>
      </Card.Content>
      <Card.Actions>
        <Button
          mode={item.is_active ? 'contained' : 'outlined'}
          onPress={() =>
            item.is_active
              ? handleBan(item.id, item.display_name || '未知')
              : handleUnban(item.id, item.display_name || '未知')
          }
          style={item.is_active ? styles.banButton : styles.unbanButton}
          textColor={item.is_active ? undefined : '#4CAF50'}
        >
          {item.is_active ? '封禁用户' : '解封用户'}
        </Button>
      </Card.Actions>
    </Card>
  );

  const renderEmptyState = () => (
    <View style={styles.emptyContainer}>
      <MaterialIcons name="search-off" size={64} color="#999" />
      <Text style={styles.emptyTitle}>未找到用户</Text>
      <Text style={styles.emptySubtitle}>请尝试其他搜索条件</Text>
    </View>
  );

  return (
    <View style={styles.container}>
      <Text style={styles.title}>用户管理</Text>
      <View style={styles.searchContainer}>
        <TextInput
          mode="outlined"
          placeholder="搜索用户ID / 邮箱 / 手机号"
          value={searchQuery}
          onChangeText={setSearchQuery}
          right={
            <TextInput.Icon
              icon="magnify"
              onPress={handleSearch}
              onPressIn={handleSearch}
            />
          }
          onSubmitEditing={handleSearch}
          style={styles.searchInput}
        />
        <Button
          mode="outlined"
          onPress={handleSearch}
          style={styles.searchButton}
          icon="magnify"
        >
          搜索
        </Button>
      </View>
      {isLoadingUsers && !refreshing ? (
        <View style={styles.loadingContainer}>
          <ActivityIndicator size="large" color="#2f95dc" />
        </View>
      ) : (
        <FlatList
          data={users}
          keyExtractor={(item) => item.id.toString()}
          renderItem={renderUserItem}
          contentContainerStyle={users.length === 0 ? styles.listEmpty : undefined}
          ListEmptyComponent={renderEmptyState}
          refreshControl={
            <RefreshControl refreshing={refreshing} onRefresh={handleRefresh} />
          }
          showsVerticalScrollIndicator={false}
        />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    padding: 16,
    backgroundColor: '#fff',
  },
  title: {
    fontSize: 20,
    fontWeight: '600',
    marginBottom: 16,
  },
  searchContainer: {
    marginBottom: 16,
  },
  searchInput: {
    marginBottom: 8,
  },
  searchButton: {
    marginTop: 8,
  },
  card: {
    marginBottom: 12,
    elevation: 2,
  },
  userInfo: {
    flexDirection: 'row',
    marginBottom: 12,
  },
  avatar: {
    width: 48,
    height: 48,
    borderRadius: 24,
    backgroundColor: '#E3F2FD',
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 12,
  },
  userDetails: {
    flex: 1,
  },
  displayName: {
    fontSize: 16,
    fontWeight: '600',
    marginBottom: 4,
  },
  email: {
    fontSize: 14,
    color: '#666',
    marginBottom: 4,
  },
  metaInfo: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 12,
  },
  metaText: {
    fontSize: 12,
    color: '#999',
  },
  createdAt: {
    fontSize: 12,
    color: '#999',
    marginTop: 4,
  },
  statusContainer: {
    alignItems: 'flex-start',
  },
  statusChip: {
    height: 24,
  },
  statusText: {
    fontSize: 12,
  },
  banButton: {
    flex: 1,
    backgroundColor: '#E53935',
  },
  unbanButton: {
    flex: 1,
    borderColor: '#4CAF50',
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  listEmpty: {
    flexGrow: 1,
  },
  emptyContainer: {
    flexGrow: 1,
    justifyContent: 'center',
    alignItems: 'center',
    paddingVertical: 64,
  },
  emptyTitle: {
    fontSize: 16,
    fontWeight: '600',
    marginTop: 16,
    color: '#333',
  },
  emptySubtitle: {
    fontSize: 14,
    color: '#666',
    marginTop: 8,
  },
});
