import { View, StyleSheet, Alert, ScrollView } from 'react-native';
import { Button, List, Text } from 'react-native-paper';
import { useAuth } from '../../src/hooks/useAuth';
import { logout as apiLogout } from '../../src/api/auth';
import { UserProfileCard } from '../../src/components/UserProfileCard';

export default function SettingsScreen() {
  const { user, logout } = useAuth();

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
            } catch (e) {
              // Ignore API logout errors - local state cleanup is what matters
            }
            // Clear local auth state - _layout.tsx will handle redirect to login
            await logout();
          },
        },
      ]
    );
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.contentContainer}>
      {/* User Profile Card */}
      <UserProfileCard user={user} />

      {/* Settings Options */}
      <View style={styles.settingsSection}>
        <Text style={styles.sectionTitle}>账户设置</Text>
        <List.Item
          title="Email"
          description={user?.email || '未设置邮箱'}
          left={(props) => <List.Icon {...props} icon="email" />}
        />
        <List.Item
          title="Display Name"
          description={user?.display_name || '未设置昵称'}
          left={(props) => <List.Icon {...props} icon="account" />}
        />
        <List.Item
          title="Phone"
          description={user?.phone || '未设置手机号'}
          left={(props) => <List.Icon {...props} icon="phone" />}
        />
      </View>

      <View style={styles.settingsSection}>
        <Text style={styles.sectionTitle}>其他</Text>
        <List.Item
          title="关于"
          description="时光胶囊·校园 v1.0"
          left={(props) => <List.Icon {...props} icon="information" />}
          onPress={() => Alert.alert('关于', '时光胶囊·校园 v1.0\n在校园地图上埋下时光胶囊，等待未来开启')}
        />
      </View>

      <Button
        mode="contained"
        onPress={handleLogout}
        style={styles.logoutButton}
        buttonColor="#d32f2f"
      >
        退出登录
      </Button>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#f5f5f5' },
  contentContainer: { paddingBottom: 32 },
  settingsSection: {
    backgroundColor: '#fff',
    marginTop: 16,
    borderTopWidth: 1,
    borderBottomWidth: 1,
    borderBottomColor: '#e0e0e0',
    borderTopColor: '#e0e0e0',
  },
  sectionTitle: {
    fontSize: 12,
    color: '#666',
    fontWeight: '600',
    paddingHorizontal: 16,
    paddingTop: 12,
    paddingBottom: 4,
  },
  logoutButton: { margin: 16 },
});
