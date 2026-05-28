import { MaterialIcons } from '@expo/vector-icons';
import { useLocalSearchParams, useRouter } from 'expo-router';
import React, { useCallback, useEffect, useState } from 'react';
import {
  ActivityIndicator,
  SafeAreaView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import { listUserCapsules } from '../../src/api/capsules';
import { TimelineView } from '../../src/components/TimelineView';
import { Capsule } from '../../src/types';

export default function UserCapsulesScreen() {
  const { userId } = useLocalSearchParams<{ userId: string }>();
  const router = useRouter();
  const [capsules, setCapsules] = useState<Capsule[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [userName, setUserName] = useState('');

  useEffect(() => {
    fetchCapsules();
  }, [userId]);

  const fetchCapsules = useCallback(async () => {
    if (!userId) return;
    setIsLoading(true);
    try {
      const data = await listUserCapsules(Number(userId));
      setCapsules(data.items);
    } catch (error) {
      console.error('Failed to fetch user capsules:', error);
    } finally {
      setIsLoading(false);
    }
  }, [userId]);

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => router.back()} style={styles.backBtn}>
          <MaterialIcons name="arrow-back" size={24} color="#333" />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>{userName ? `${userName}的胶囊` : 'TA的胶囊'}</Text>
        <View style={{ width: 40 }} />
      </View>

      {isLoading ? (
        <ActivityIndicator size="large" style={styles.loading} />
      ) : capsules.length === 0 ? (
        <View style={styles.empty}>
          <MaterialIcons name="inventory-2" size={64} color="#ccc" />
          <Text style={styles.emptyText}>暂无胶囊</Text>
        </View>
      ) : (
        <TimelineView
          capsules={capsules}
          sortBy="created_at"
          onCapsulePress={(capsule) => {
            router.push({ pathname: '/capsule/[id]', params: { id: String(capsule.id) } });
          }}
          onDetailPress={(capsuleId) => {
            router.push({ pathname: '/capsule/[id]', params: { id: String(capsuleId) } });
          }}
        />
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#f5f5f5' },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingVertical: 12,
    backgroundColor: '#fff',
    borderBottomWidth: 1,
    borderBottomColor: '#e0e0e0',
  },
  backBtn: { padding: 4 },
  headerTitle: { fontSize: 17, fontWeight: '600', color: '#333' },
  loading: { flex: 1, justifyContent: 'center' },
  empty: { flex: 1, justifyContent: 'center', alignItems: 'center' },
  emptyText: { fontSize: 16, color: '#999', marginTop: 12 },
});
