import React, { useState } from 'react';
import { View, Text, StyleSheet, ActivityIndicator, Alert } from 'react-native';
import { Button } from 'react-native-paper';
import { MaterialIcons } from '@expo/vector-icons';
import { checkin, batchUnlock, UnlockablePreview } from '../api/checkin';
import { Capsule } from '../types';
import * as Location from 'expo-location';

interface UnlockSectionProps {
  capsule: Capsule;
  onUnlocked: () => void;
}

export function UnlockSection({ capsule, onUnlocked }: UnlockSectionProps) {
  const [loading, setLoading] = useState(false);

  if (capsule.status === 'unlocked') {
    return (
      <View style={styles.container}>
        <View style={styles.unlockedBadge}>
          <MaterialIcons name="lock-open" size={18} color="#4CAF50" />
          <Text style={styles.unlockedText}>已解锁</Text>
        </View>
      </View>
    );
  }

  if (capsule.status !== 'published') {
    return null;
  }

  const unlockTypeLabel: Record<string, string> = {
    time: '时间解锁',
    location: '位置解锁',
    none: '无限制',
  };

  const handleUnlock = async () => {
    setLoading(true);
    try {
      const { status } = await Location.requestForegroundPermissionsAsync();
      if (status !== 'granted') {
        Alert.alert('需要位置权限', '解锁需要获取您的位置信息');
        return;
      }

      const loc = await Location.getCurrentPositionAsync({});
      // Convert WGS84 to GCJ-02 for backend
      const { wgs84ToGcj02 } = require('../utils/coords');
      const gcj = wgs84ToGcj02(loc.coords.latitude, loc.coords.longitude);

      const nearby = await checkin(gcj.lat, gcj.lng);
      const found = nearby.find((c: UnlockablePreview) => c.id === capsule.id);

      if (!found) {
        Alert.alert('无法解锁', '您当前不在该胶囊的解锁范围内，或解锁条件尚未满足。');
        return;
      }

      const result = await batchUnlock([capsule.id], gcj.lat, gcj.lng);

      if (result.unlocked.length > 0) {
        Alert.alert('解锁成功！', `"${capsule.title}" 已成功解锁`);
        onUnlocked();
      } else if (result.failed.length > 0) {
        Alert.alert('解锁失败', result.failed[0].reason);
      }
    } catch (error: any) {
      Alert.alert('解锁失败', error?.message || '请重试');
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={styles.container}>
      <View style={styles.row}>
        <MaterialIcons name="lock" size={18} color="#F44336" />
        <Text style={styles.label}>
          解锁条件: {unlockTypeLabel[capsule.unlock_type] || capsule.unlock_type}
        </Text>
      </View>
      {capsule.unlock_at && (
        <Text style={styles.hint}>
          解锁时间: {new Date(capsule.unlock_at).toLocaleString()}
        </Text>
      )}
      {capsule.unlock_type === 'location' && capsule.geofence_radius != null && (
        <Text style={styles.hint}>
          需在 {capsule.geofence_radius}m 范围内
        </Text>
      )}
      <Button
        mode="contained"
        icon="lock-open-variant"
        onPress={handleUnlock}
        loading={loading}
        disabled={loading}
        style={styles.button}
      >
        打卡解锁
      </Button>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    marginTop: 8,
    padding: 12,
    backgroundColor: '#FFF8E1',
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#FFE082',
  },
  row: { flexDirection: 'row', alignItems: 'center', marginBottom: 4 },
  label: { fontSize: 14, fontWeight: '600', marginLeft: 4, color: '#333' },
  hint: { fontSize: 12, color: '#666', marginLeft: 22, marginBottom: 4 },
  button: { marginTop: 8 },
  unlockedBadge: { flexDirection: 'row', alignItems: 'center' },
  unlockedText: { fontSize: 14, fontWeight: '600', color: '#4CAF50', marginLeft: 4 },
});
