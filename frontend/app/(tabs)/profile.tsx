import { View, Text, StyleSheet } from 'react-native';
import { useAuth } from '../../src/hooks/useAuth';
import { useRouter } from 'expo-router';
import { Button } from 'react-native-paper';

export default function ProfileScreen() {
  const { user } = useAuth();
  const router = useRouter();

  return (
    <View style={styles.container}>
      <Text style={styles.title}>My Capsules</Text>
      <Text style={styles.subtitle}>{user?.display_name || user?.email}</Text>

      {user?.role === 'admin' && (
        <Button
          mode="contained"
          icon="shield"
          onPress={() => router.push('/(admin)/index')}
          style={styles.adminButton}
        >
          管理入口
        </Button>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, justifyContent: 'center', alignItems: 'center' },
  title: { fontSize: 24, fontWeight: 'bold' },
  subtitle: { fontSize: 14, color: '#666', marginTop: 8 },
  adminButton: {
    marginTop: 24,
    paddingHorizontal: 16,
  },
});
