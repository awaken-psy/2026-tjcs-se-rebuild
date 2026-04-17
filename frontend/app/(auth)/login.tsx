import { useState } from 'react';
import { View, StyleSheet } from 'react-native';
import {
  TextInput,
  Button,
  Text,
  HelperText,
  SegmentedButtons,
  ActivityIndicator,
} from 'react-native-paper';
import { useRouter } from 'expo-router';
import {
  loginWithEmail,
  loginWithPhoneAndPassword,
  loginWithPhoneAndCode,
  requestSmsCode,
} from '../../src/api/auth';
import { useAuth } from '../../src/hooks/useAuth';

type LoginMethod = 'password' | 'code';

export default function LoginScreen() {
  const [loginMethod, setLoginMethod] = useState<LoginMethod>('password');
  const [inputValue, setInputValue] = useState('');
  const [password, setPassword] = useState('');
  const [code, setCode] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [sendingCode, setSendingCode] = useState(false);
  const [codeSent, setCodeSent] = useState(false);
  const router = useRouter();
  const { setUser } = useAuth();

  const isEmail = (input: string): boolean => {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(input);
  };

  const isPhone = (input: string): boolean => {
    return /^1[3-9]\d{9}$/.test(input);
  };

  const handlePasswordLogin = async () => {
    setLoading(true);
    setError('');
    try {
      let user;
      if (isEmail(inputValue)) {
        user = await loginWithEmail(inputValue, password);
      } else if (isPhone(inputValue)) {
        user = await loginWithPhoneAndPassword(inputValue, password);
      } else {
        setError('请输入有效的邮箱或手机号');
        return;
      }
      setUser(user);
    } catch (err: any) {
      const errorData = err.response?.data?.detail;
      const errorMessage = typeof errorData === 'string'
        ? errorData
        : errorData?.detail || '登录失败';
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  const handleCodeLogin = async () => {
    if (!isPhone(inputValue)) {
      setError('请输入有效的手机号');
      return;
    }
    if (!code) {
      setError('请输入验证码');
      return;
    }

    setLoading(true);
    setError('');
    try {
      const user = await loginWithPhoneAndCode(inputValue, code);
      setUser(user);
    } catch (err: any) {
      const errorData = err.response?.data?.detail;
      const errorMessage = typeof errorData === 'string'
        ? errorData
        : errorData?.detail || '登录失败';
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  const handleSendCode = async () => {
    if (!isPhone(inputValue)) {
      setError('请输入有效的手机号');
      return;
    }

    setSendingCode(true);
    setError('');
    try {
      await requestSmsCode(inputValue);
      setCodeSent(true);
    } catch (err: any) {
      const errorData = err.response?.data?.detail;
      const errorMessage = typeof errorData === 'string'
        ? errorData
        : errorData?.detail || '发送验证码失败';
      setError(errorMessage);
    } finally {
      setSendingCode(false);
    }
  };

  const handleLogin = () => {
    if (loginMethod === 'password') {
      handlePasswordLogin();
    } else {
      handleCodeLogin();
    }
  };

  return (
    <View style={styles.container}>
      <Text variant="headlineMedium" style={styles.title}>
        时光胶囊
      </Text>

      <SegmentedButtons
        value={loginMethod}
        onValueChange={(value) => {
          setLoginMethod(value as LoginMethod);
          setError('');
          setInputValue('');
          setPassword('');
          setCode('');
          setCodeSent(false);
        }}
        buttons={[
          { value: 'password', label: '密码登录' },
          { value: 'code', label: '验证码登录' },
        ]}
        style={styles.tabs}
      />

      {loginMethod === 'password' && (
        <>
          <TextInput
            label="邮箱/手机号"
            value={inputValue}
            onChangeText={setInputValue}
            autoCapitalize="none"
            keyboardType="email-address"
            style={styles.input}
            placeholder="请输入邮箱或手机号"
          />
          <TextInput
            label="密码"
            value={password}
            onChangeText={setPassword}
            secureTextEntry
            style={styles.input}
            placeholder="请输入密码"
          />
        </>
      )}

      {loginMethod === 'code' && (
        <>
          <TextInput
            label="手机号"
            value={inputValue}
            onChangeText={(value) => {
              setInputValue(value);
              setCodeSent(false);
            }}
            keyboardType="phone-pad"
            maxLength={11}
            style={styles.input}
            placeholder="请输入手机号"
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
        </>
      )}

      {error ? <HelperText type="error">{error}</HelperText> : null}

      <Button
        mode="contained"
        onPress={handleLogin}
        loading={loading}
        disabled={loading}
        style={styles.button}
      >
        登录
      </Button>

      <Button
        mode="text"
        onPress={() => router.push('/register')}
        style={styles.link}
      >
        还没有账号？去注册
      </Button>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: 20, justifyContent: 'center' },
  title: { textAlign: 'center', marginBottom: 30 },
  tabs: { marginBottom: 20 },
  input: { marginBottom: 12 },
  codeRow: { flexDirection: 'row', alignItems: 'flex-start', gap: 8 },
  codeInput: { flex: 1 },
  sendCodeButton: { marginTop: 12, height: 56 },
  sendCodeLabel: { fontSize: 12 },
  button: { marginTop: 16 },
  link: { marginTop: 8 },
});
