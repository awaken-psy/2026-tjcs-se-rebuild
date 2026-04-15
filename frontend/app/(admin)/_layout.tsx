import { Stack } from 'expo-router';
import { useAuth } from '../../src/hooks/useAuth';
import { Redirect } from 'expo-router';
import { View, ActivityIndicator, StyleSheet } from 'react-native';

export default function AdminLayout() {
  const { user, isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <View style={styles.container}>
        <ActivityIndicator size="large" />
      </View>
    );
  }

  // Redirect non-admin users
  if (!isAuthenticated || user?.role !== 'admin') {
    return <Redirect href="/(tabs)/profile" />;
  }

  return (
    <Stack>
      <Stack.Screen name="index" options={{ title: '管理后台' }} />
      <Stack.Screen name="reports" options={{ title: '举报审核' }} />
      <Stack.Screen name="users" options={{ title: '用户管理' }} />
      <Stack.Screen name="logs" options={{ title: '操作日志' }} />
    </Stack>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
});
