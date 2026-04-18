import { useState, useRef, useEffect } from 'react';
import { View, StyleSheet, AppState, AppStateStatus } from 'react-native';
import {
  TextInput,
  Button,
  Text,
  HelperText,
  SegmentedButtons,
  ActivityIndicator,
  Snackbar,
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

  // Per-field error states
  const [inputError, setInputError] = useState('');
  const [passwordError, setPasswordError] = useState('');
  const [codeError, setCodeError] = useState('');
  const [error, setError] = useState('');

  const [loading, setLoading] = useState(false);
  const [sendingCode, setSendingCode] = useState(false);
  const [countdown, setCountdown] = useState(0);
  const [snackbarVisible, setSnackbarVisible] = useState(false);
  const [snackbarMessage, setSnackbarMessage] = useState('');

  const router = useRouter();
  const { setUser } = useAuth();

  // Refs for countdown management
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const backgroundTimeRef = useRef<number | null>(null);

  // Listen to app state changes to handle background/foreground transitions
  useEffect(() => {
    const subscription = AppState.addEventListener('change', (nextAppState: AppStateStatus) => {
      if (nextAppState === 'background' && countdown > 0) {
        backgroundTimeRef.current = Date.now();
      } else if (nextAppState === 'active' && backgroundTimeRef.current !== null && countdown > 0) {
        const elapsedInBackground = Date.now() - backgroundTimeRef.current;
        const secondsInBackground = Math.floor(elapsedInBackground / 1000);
        const newCountdown = Math.max(0, countdown - secondsInBackground);
        setCountdown(newCountdown);
        backgroundTimeRef.current = null;

        if (newCountdown === 0 && timerRef.current) {
          clearInterval(timerRef.current);
          timerRef.current = null;
        }
      }
    });

    return () => {
      subscription.remove();
    };
  }, [countdown]);

  // Cleanup timer on component unmount
  useEffect(() => {
    return () => {
      if (timerRef.current) {
        clearInterval(timerRef.current);
      }
    };
  }, []);

  // Validation functions
  const isEmail = (input: string): boolean => {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(input);
  };

  const isPhone = (input: string): boolean => {
    return /^1[3-9]\d{9}$/.test(input);
  };

  // Real-time validation functions
  const validateInput = (value: string): string => {
    if (!value) return '';
    if (isEmail(value) || isPhone(value)) return '';
    return '请输入有效的邮箱或手机号';
  };

  const validatePassword = (value: string): string => {
    if (!value) return '';
    if (value.length < 6) return '密码至少需要6个字符';
    return '';
  };

  const validateCode = (value: string): string => {
    if (!value) return '';
    if (value.length < 4) return '请输入完整的验证码';
    return '';
  };

  // Input change handlers with real-time validation
  const handleInputChange = (value: string) => {
    setInputValue(value);
    setInputError(validateInput(value));
  };

  const handlePasswordChange = (value: string) => {
    setPassword(value);
    setPasswordError(validatePassword(value));
  };

  const handleCodeChange = (value: string) => {
    setCode(value);
    setCodeError('');
  };

  const clearFieldErrors = () => {
    setInputError('');
    setPasswordError('');
    setCodeError('');
    setError('');
  };

  const handlePasswordLogin = async () => {
    setLoading(true);
    clearFieldErrors();

    // Validate input
    const inputValidationError = validateInput(inputValue);
    if (inputValidationError) {
      setInputError(inputValidationError);
      setLoading(false);
      return;
    }

    // Validate password
    if (!password) {
      setPasswordError('请输入密码');
      setLoading(false);
      return;
    }
    const passwordValidationError = validatePassword(password);
    if (passwordValidationError) {
      setPasswordError(passwordValidationError);
      setLoading(false);
      return;
    }

    try {
      let user;
      if (isEmail(inputValue)) {
        user = await loginWithEmail(inputValue, password);
      } else if (isPhone(inputValue)) {
        user = await loginWithPhoneAndPassword(inputValue, password);
      }

      if (user) {
        setUser(user);
      }
      setSnackbarMessage('登录成功！');
      setSnackbarVisible(true);

      setTimeout(() => {
        router.replace('/(tabs)');
      }, 1000);
    } catch (err: any) {
      // Log full error structure for debugging
      console.log('[Login Password] Error caught:', {
        message: err?.message,
        response: err?.response,
        data: err?.response?.data,
        status: err?.response?.status,
        code: err?.code,
      });

      // Handle backend error structure: {detail: {code: "XXX", detail: "XXX"}}
      const errorCode = err.response?.data?.detail?.code || err.response?.data?.code;
      const errorData = err.response?.data?.detail?.detail || err.response?.data?.detail;

      // Handle specific error codes with user-friendly messages
      if (errorCode === 'INVALID_CREDENTIALS') {
        if (isEmail(inputValue)) {
          setInputError('邮箱或密码不正确');
        } else {
          setInputError('手机号或密码不正确');
        }
      } else if (errorCode === 'ACCOUNT_LOCKED') {
        setError('账号已被锁定，请稍后再试或联系客服');
      } else if (errorCode === 'USER_NOT_FOUND') {
        setInputError('该账号不存在，请先注册');
      } else if (typeof errorData === 'string') {
        setError(errorData);
      } else if (err.response?.data?.detail?.detail) {
        setError(err.response.data.detail.detail);
      } else {
        setError('登录失败，请稍后重试');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleCodeLogin = async () => {
    setLoading(true);
    clearFieldErrors();

    // Validate phone
    if (!isPhone(inputValue)) {
      setInputError('请输入有效的手机号');
      setLoading(false);
      return;
    }

    // Validate code
    if (!code) {
      setCodeError('请输入验证码');
      setLoading(false);
      return;
    }

    try {
      const user = await loginWithPhoneAndCode(inputValue, code);
      setUser(user);
      setSnackbarMessage('登录成功！');
      setSnackbarVisible(true);

      setTimeout(() => {
        router.replace('/(tabs)');
      }, 1000);
    } catch (err: any) {
      // Log full error structure for debugging
      console.log('[Login Code] Error caught:', {
        message: err?.message,
        response: err?.response,
        data: err?.response?.data,
        status: err?.response?.status,
        code: err?.code,
      });

      // Handle backend error structure: {detail: {code: "XXX", detail: "XXX"}}
      const errorCode = err.response?.data?.detail?.code || err.response?.data?.code;
      const errorData = err.response?.data?.detail?.detail || err.response?.data?.detail;

      // Handle specific error codes with user-friendly messages
      if (errorCode === 'INVALID_CREDENTIALS') {
        setCodeError('验证码不正确');
      } else if (errorCode === 'ACCOUNT_LOCKED') {
        setError('账号已被锁定，请稍后再试或联系客服');
      } else if (errorCode === 'INVALID_SMS_CODE') {
        setCodeError('验证码无效或已过期');
      } else if (errorCode === 'USER_NOT_FOUND') {
        setInputError('该手机号未注册，请先注册');
      } else if (typeof errorData === 'string') {
        setError(errorData);
      } else if (err.response?.data?.detail?.detail) {
        setError(err.response.data.detail.detail);
      } else {
        setError('登录失败，请稍后重试');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleSendCode = async () => {
    clearFieldErrors();

    // Validate phone
    if (!isPhone(inputValue)) {
      setInputError('请输入有效的手机号');
      return;
    }

    setSendingCode(true);

    try {
      await requestSmsCode(inputValue);
      setSnackbarMessage('验证码已发送到您的手机');
      setSnackbarVisible(true);

      // Clear any existing timer
      if (timerRef.current) {
        clearInterval(timerRef.current);
      }

      // Start countdown
      setCountdown(60);
      timerRef.current = setInterval(() => {
        setCountdown((prev) => {
          if (prev <= 1) {
            if (timerRef.current) {
              clearInterval(timerRef.current);
              timerRef.current = null;
            }
            return 0;
          }
          return prev - 1;
        });
      }, 1000);
    } catch (err: any) {
      // Handle backend error structure: {detail: {code: "XXX", detail: "XXX"}}
      const errorData = err.response?.data?.detail?.detail || err.response?.data?.detail;

      if (typeof errorData === 'string') {
        setInputError(errorData);
      } else if (err.response?.data?.detail?.detail) {
        setInputError(err.response.data.detail.detail);
      } else {
        setInputError('发送验证码失败，请稍后重试');
      }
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
          clearFieldErrors();
          setInputValue('');
          setPassword('');
          setCode('');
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
            onChangeText={handleInputChange}
            autoCapitalize="none"
            keyboardType="email-address"
            style={styles.input}
            placeholder="请输入邮箱或手机号"
            error={!!inputError}
          />
          <HelperText type="error" visible={!!inputError}>
            {inputError}
          </HelperText>
          <TextInput
            label="密码"
            value={password}
            onChangeText={handlePasswordChange}
            secureTextEntry
            style={styles.input}
            placeholder="请输入密码"
            error={!!passwordError}
          />
          <HelperText type="error" visible={!!passwordError}>
            {passwordError}
          </HelperText>
        </>
      )}

      {loginMethod === 'code' && (
        <>
          <TextInput
            label="手机号"
            value={inputValue}
            onChangeText={handleInputChange}
            keyboardType="phone-pad"
            maxLength={11}
            style={styles.input}
            placeholder="请输入手机号"
            error={!!inputError}
          />
          <HelperText type="error" visible={!!inputError}>
            {inputError}
          </HelperText>
          <View style={styles.codeContainer}>
            <TextInput
              label="验证码"
              value={code}
              onChangeText={handleCodeChange}
              keyboardType="number-pad"
              maxLength={6}
              style={[styles.input, styles.codeInput]}
              placeholder="请输入验证码"
              error={!!codeError}
            />
            <Button
              mode="outlined"
              onPress={handleSendCode}
              disabled={sendingCode || countdown > 0 || !isPhone(inputValue)}
              style={styles.codeButton}
            >
              {sendingCode ? (
                <ActivityIndicator size="small" />
              ) : countdown > 0 ? (
                `${countdown}s`
              ) : (
                '获取验证码'
              )}
            </Button>
          </View>
          <HelperText type="error" visible={!!codeError}>
            {codeError}
          </HelperText>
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
        onPress={() => router.push('/reset-password')}
        style={styles.forgotPassword}
      >
        忘记密码？
      </Button>

      <Button
        mode="text"
        onPress={() => router.push('/register')}
        style={styles.link}
      >
        还没有账号？去注册
      </Button>

      {/* Snackbar for success/error messages */}
      <Snackbar
        visible={snackbarVisible}
        onDismiss={() => setSnackbarVisible(false)}
        duration={1500}
        action={{
          label: '确定',
          onPress: () => setSnackbarVisible(false),
        }}
      >
        {snackbarMessage}
      </Snackbar>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: 20, justifyContent: 'center' },
  title: { textAlign: 'center', marginBottom: 30 },
  tabs: { marginBottom: 20 },
  input: { marginBottom: 0 },
  codeContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 0,
  },
  codeInput: { flex: 1, marginRight: 8 },
  codeButton: { minWidth: 110 },
  button: { marginTop: 16 },
  forgotPassword: { marginTop: 8 },
  link: { marginTop: 8 },
});
