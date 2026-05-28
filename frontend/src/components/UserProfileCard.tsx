import React, { useEffect, useState } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, ActivityIndicator } from 'react-native';
import { Card, Avatar, useTheme } from 'react-native-paper';
import { useRouter } from 'expo-router';
import { MaterialIcons } from '@expo/vector-icons';
import { getCapsuleStats, getTopLikedCapsules, CapsuleStats } from '../api/capsules';
import api from '../api/client';
import { User } from '../types';

interface UserProfileProps {
  user: User | null;
}

interface UserStats {
  capsules_created: number;
  capsules_unlocked: number;
  capsules_collected: number;
}

export function UserProfileCard({ user }: UserProfileProps) {
  const theme = useTheme();
  const router = useRouter();
  const [stats, setStats] = useState<UserStats | null>(null);
  const [topLikedCapsules, setTopLikedCapsules] = useState<CapsuleStats[]>([]);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    if (user) {
      fetchUserData();
    }
  }, [user]);

  const fetchUserData = async () => {
    setIsLoading(true);
    try {
      // Fetch user stats
      const statsResponse = await api.get<{ capsules_created: number; capsules_unlocked: number; capsules_collected: number }>('/users/me/stats');
      setStats(statsResponse.data);

      // Fetch top-liked capsules
      const topLikedResponse = await getTopLikedCapsules(3);
      setTopLikedCapsules(topLikedResponse.items);
    } catch (error) {
      console.error('Failed to fetch user data:', error);
    } finally {
      setIsLoading(false);
    }
  };

  if (!user) {
    return null;
  }

  const displayName = user.display_name || '未设置昵称';
  const email = user.email || '未设置邮箱';
  const phone = user.phone || '未设置手机号';

  return (
    <View style={styles.container}>
      <Card style={styles.card}>
        <Card.Content>
          {/* Avatar and Basic Info */}
          <View style={styles.header}>
            <Avatar.Text
              size={70}
              label={displayName.charAt(0).toUpperCase()}
              source={user.avatar_url ? { uri: user.avatar_url } : undefined}
              style={styles.avatar}
            />
            <View style={styles.userInfo}>
              <Text style={styles.displayName}>{displayName}</Text>
              <View style={styles.contactRow}>
                <MaterialIcons name="email" size={16} color="#666" />
                <Text style={styles.contactText}>{email}</Text>
              </View>
              <View style={styles.contactRow}>
                <MaterialIcons name="phone" size={16} color="#666" />
                <Text style={styles.contactText}>{phone}</Text>
              </View>
            </View>
          </View>

          {/* Stats Section */}
          {isLoading ? (
            <ActivityIndicator size="small" color="#2f95dc" style={styles.loading} />
          ) : stats ? (
            <View style={styles.statsContainer}>
              <View style={styles.statItem}>
                <Text style={styles.statValue}>{stats.capsules_created}</Text>
                <Text style={styles.statLabel}>创建</Text>
              </View>
              <View style={styles.statDivider} />
              <View style={styles.statItem}>
                <Text style={styles.statValue}>{stats.capsules_unlocked}</Text>
                <Text style={styles.statLabel}>解锁</Text>
              </View>
              <View style={styles.statDivider} />
              <View style={styles.statItem}>
                <Text style={styles.statValue}>{stats.capsules_collected}</Text>
                <Text style={styles.statLabel}>收集</Text>
              </View>
            </View>
          ) : null}
        </Card.Content>
      </Card>

      {/* Top Liked Capsules */}
      {topLikedCapsules.length > 0 && (
        <Card style={styles.topCapsulesCard}>
          <Card.Content>
            <Text style={styles.sectionTitle}>🏆 热门胶囊</Text>
            <View style={styles.topCapsulesList}>
              {topLikedCapsules.map((capsule, index) => (
                <TouchableOpacity
                  key={capsule.capsule_id}
                  style={styles.topCapsuleItem}
                  onPress={() => router.push({ pathname: '/capsule/[id]', params: { id: String(capsule.capsule_id) } })}
                >
                  <View style={styles.rankBadge}>
                    <Text style={styles.rankText}>{index + 1}</Text>
                  </View>
                  <View style={styles.topCapsuleContent}>
                    <Text style={styles.topCapsuleTitle} numberOfLines={1}>
                      {capsule.title}
                    </Text>
                    {capsule.content && (
                      <Text style={styles.topCapsulePreview} numberOfLines={2}>
                        {capsule.content}
                      </Text>
                    )}
                    <View style={styles.topCapsuleStats}>
                      <View style={styles.topCapsuleStat}>
                        <MaterialIcons name="visibility" size={14} color="#666" />
                        <Text style={styles.topCapsuleStatText}>{capsule.views_count}</Text>
                      </View>
                      <View style={styles.topCapsuleStat}>
                        <MaterialIcons name="favorite" size={14} color="#ff5252" />
                        <Text style={styles.topCapsuleStatText}>{capsule.likes_count}</Text>
                      </View>
                      <View style={styles.topCapsuleStat}>
                        <MaterialIcons name="lock-open" size={14} color="#2f95dc" />
                        <Text style={styles.topCapsuleStatText}>{capsule.unlocks_count}</Text>
                      </View>
                    </View>
                  </View>
                </TouchableOpacity>
              ))}
            </View>
          </Card.Content>
        </Card>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    padding: 16,
    gap: 12,
  },
  card: {
    borderRadius: 12,
    elevation: 2,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 16,
  },
  avatar: {
    backgroundColor: '#2f95dc',
  },
  userInfo: {
    flex: 1,
  },
  displayName: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#333',
    marginBottom: 8,
  },
  contactRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    marginBottom: 4,
  },
  contactText: {
    fontSize: 14,
    color: '#666',
  },
  statsContainer: {
    flexDirection: 'row',
    justifyContent: 'space-around',
    marginTop: 16,
    paddingTop: 16,
    borderTopWidth: 1,
    borderTopColor: '#e0e0e0',
  },
  statItem: {
    alignItems: 'center',
  },
  statValue: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#2f95dc',
  },
  statLabel: {
    fontSize: 12,
    color: '#666',
    marginTop: 4,
  },
  statDivider: {
    width: 1,
    backgroundColor: '#e0e0e0',
  },
  loading: {
    marginTop: 16,
  },
  topCapsulesCard: {
    borderRadius: 12,
    elevation: 2,
  },
  sectionTitle: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#333',
    marginBottom: 12,
  },
  topCapsuleItem: {
    backgroundColor: '#f5f5f5',
    borderRadius: 8,
    padding: 12,
    marginBottom: 8,
    flexDirection: 'row',
    alignItems: 'center',
    borderWidth: 1,
    borderColor: '#e0e0e0',
  },
  rankBadge: {
    width: 28,
    height: 28,
    borderRadius: 14,
    backgroundColor: '#FFD700',
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 12,
  },
  rankText: {
    fontSize: 14,
    fontWeight: 'bold',
    color: '#fff',
  },
  topCapsuleContent: {
    flex: 1,
  },
  topCapsuleTitle: {
    fontSize: 14,
    fontWeight: '600',
    color: '#333',
    marginBottom: 4,
  },
  topCapsulePreview: {
    fontSize: 12,
    color: '#666',
    marginBottom: 6,
    lineHeight: 16,
  },
  topCapsuleStats: {
    flexDirection: 'row',
    gap: 8,
  },
  topCapsuleStat: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  topCapsuleStatText: {
    fontSize: 12,
    color: '#666',
  },
});
