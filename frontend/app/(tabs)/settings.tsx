import { View, StyleSheet, Alert } from 'react-native';
import { Button, List, Text } from 'react-native-paper';
import { useRouter } from 'expo-router';
import { useAuth } from '../../src/hooks/useAuth';
import { logout as apiLogout } from '../../src/api/auth';

export default function SettingsScreen() {
  const { user, logout } = useAuth();
  const router = useRouter();

  const handleLogout = async () => {
    Alert.alert(
      'Logout',
      'Are you sure you want to logout?',
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Logout',
          style: 'destructive',
          onPress: async () => {
            try {
              await apiLogout();
            } catch {
              // Ignore API errors, proceed with local logout
            }
            await logout();
            router.replace('/');
          },
        },
      ]
    );
  };

  return (
    <View style={styles.container}>
      <List.Item
        title="Email"
        description={user?.email}
        left={(props) => <List.Icon {...props} icon="email" />}
      />
      <List.Item
        title="Display Name"
        description={user?.display_name || 'Not set'}
        left={(props) => <List.Icon {...props} icon="account" />}
      />
      <Button
        mode="contained"
        onPress={handleLogout}
        style={styles.logoutButton}
        buttonColor="#d32f2f"
      >
        Logout
      </Button>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: 16 },
  logoutButton: { marginTop: 32 },
});
