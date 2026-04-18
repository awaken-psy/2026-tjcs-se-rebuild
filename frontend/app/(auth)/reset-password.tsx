import { useState } from 'react';
import { View, StyleSheet } from 'react-native';
import {
  TextInput,
  Button,
  Text,
  HelperText,
  ActivityIndicator,
} from 'react-native-paper';
import { useRouter } from 'expo-router';
import { requestPasswordResetCode, resetPassword } from '../../src/api/auth';

// Error code to Chinese message mapping
function getErrorMessage(err: any): string {
  const errorCode = err.response?.data?.code;
  const errorDetail = err.response?.data?.detail;

  // Map backend error codes to user-friendly Chinese messages
  const errorMessages: Record<string, string> = {
    ACCOUNT_NOT_FOUND: '该邮箱或手机号未注册',
    INVALID_CODE: '验证码错误或已过期',
    WEAK_PASSWORD: '密码至少需要8个字符，且必须包含字母和数字',
  };

  // If we have a mapped error code, use it
  if (errorCode && errorMessages[errorCode]) {
    return errorMessages[errorCode];
  }

  // Fall back to the detail message if available
  if (typeof errorDetail === 'string') {
    return errorDetail;
  }

  // Generic fallback
  return '操作失败，请稍后重试';
}

export default function ResetPasswordScreen() {
  const [emailOrPhone, setEmailOrPhone] = useState('');
  const [code, setCode] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [sendingCode, setSendingCode] = useState(false);
  const [codeSent, setCodeSent] = useState(false);
  const [success, setSuccess] = useState(false);
  const router = useRouter();

  const handleSendCode = async () => {
    if (!emailOrPhone.trim()) {
      setError('请输入邮箱或手机号');
      return;
    }

    setSendingCode(true);
    setError('');
    try {
      await requestPasswordResetCode(emailOrPhone);
      setCodeSent(true);
    } catch (err: any) {
      setError(getErrorMessage(err));
    } finally {
      setSendingCode(false);
    }
  };

  const handleReset = async () => {
    if (!code) {
      setError('请输入验证码');
      return;
    }
    if (!newPassword) {
      setError('请输入新密码');
      return;
    }
    if (newPassword !== confirmPassword) {
      setError('两次输入的密码不一致');
      return;
    }
    if (newPassword.length < 8) {
      setError('密码至少需要8个字符');
      return;
    }

    setLoading(true);
    setError('');
    try {
      await resetPassword(emailOrPhone, code, newPassword);
      setSuccess(true);
      setTimeout(() => {
        router.push('/login');
      }, 1500);
    } catch (err: any) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={styles.container}>
      <Text variant="headlineMedium" style={styles.title}>
        重置密码
      </Text>

      <TextInput
        label="邮箱或手机号"
        value={emailOrPhone}
        onChangeText={setEmailOrPhone}
        autoCapitalize="none"
        keyboardType="email-address"
        style={styles.input}
        placeholder="请输入邮箱或手机号"
      />

      <View style={styles.codeRow}>
        <TextInput
          label="验证码"
          value={code}
          onChangeText={setCode}
          keyboardType="number-pad"
          maxLength={4}
          style={[styles.input, styles.codeInput]}
          placeholder="请输入验证码"
        />
        <Button
          mode="outlined"
          onPress={handleSendCode}
          disabled={sendingCode || codeSent}
          style={styles.sendCodeButton}
          labelStyle={styles.sendCodeLabel}
        >
          {sendingCode ? (
            <ActivityIndicator size="small" />
          ) : codeSent ? (
            '已发送'
          ) : (
            '获取验证码'
          )}
        </Button>
      </View>

      <TextInput
        label="新密码"
        value={newPassword}
        onChangeText={setNewPassword}
        secureTextEntry
        style={styles.input}
        placeholder="至少8个字符，包含字母和数字"
      />

      <TextInput
        label="确认密码"
        value={confirmPassword}
        onChangeText={setConfirmPassword}
        secureTextEntry
        style={styles.input}
        placeholder="请再次输入新密码"
      />

      {error ? <HelperText type="error">{error}</HelperText> : null}
      {success ? <HelperText type="info">密码重置成功，即将跳转到登录页面...</HelperText> : null}

      <Button
        mode="contained"
        onPress={handleReset}
        loading={loading}
        disabled={loading}
        style={styles.button}
      >
        重置密码
      </Button>

      <Button
        mode="text"
        onPress={() => router.push('/login')}
        style={styles.link}
      >
        返回登录
      </Button>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: 20, justifyContent: 'center' },
  title: { textAlign: 'center', marginBottom: 30 },
  input: { marginBottom: 12 },
  codeRow: { flexDirection: 'row', alignItems: 'flex-start', gap: 8 },
  codeInput: { flex: 1 },
  sendCodeButton: { marginTop: 12, height: 56 },
  sendCodeLabel: { fontSize: 12 },
  button: { marginTop: 16 },
  link: { marginTop: 8 },
});
