import { useState, useRef, useEffect } from 'react';
import { View, StyleSheet, AppState, AppStateStatus } from 'react-native';
import { TextInput, Button, Text, HelperText, Snackbar, SegmentedButtons } from 'react-native-paper';
import { useRouter } from 'expo-router';
import { registerWithEmail, registerWithPhone, requestEmailCode, requestSmsCode } from '../../src/api/auth';
import { getMe } from '../../src/api/users';
import { useAuth } from '../../src/hooks/useAuth';

type RegisterMethod = 'email' | 'phone';

export default function RegisterScreen() {
  const [method, setMethod] = useState<RegisterMethod>('email');
  const [email, setEmail] = useState('');
  const [emailCode, setEmailCode] = useState('');
  const [phone, setPhone] = useState('');
  const [code, setCode] = useState('');
  const [password, setPassword] = useState('');
  const [displayName, setDisplayName] = useState('');

  // Per-field error states
  const [emailError, setEmailError] = useState('');
  const [emailCodeError, setEmailCodeError] = useState('');
  const [phoneError, setPhoneError] = useState('');
  const [codeError, setCodeError] = useState('');
  const [passwordError, setPasswordError] = useState('');
  const [displayNameError, setDisplayNameError] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [sendingCode, setSendingCode] = useState(false);
  const [sendingEmailCode, setSendingEmailCode] = useState(false);
  const [countdown, setCountdown] = useState(0);
  const [snackbarVisible, setSnackbarVisible] = useState(false);
  const [snackbarMessage, setSnackbarMessage] = useState('');
  const router = useRouter();
  const { setUser } = useAuth();

  // Refs for countdown management
  const timerRef = useRef<number | null>(null);
  const backgroundTimeRef = useRef<number | null>(null);

  // Listen to app state changes to handle background/foreground transitions
  useEffect(() => {
    const subscription = AppState.addEventListener('change', (nextAppState: AppStateStatus) => {
      if (nextAppState === 'background' && countdown > 0) {
        // Record the time when app goes to background
        backgroundTimeRef.current = Date.now();
      } else if (nextAppState === 'active' && backgroundTimeRef.current !== null && countdown > 0) {
        // Calculate time spent in background and adjust countdown
        const elapsedInBackground = Date.now() - backgroundTimeRef.current;
        const secondsInBackground = Math.floor(elapsedInBackground / 1000);
        const newCountdown = Math.max(0, countdown - secondsInBackground);
        setCountdown(newCountdown);
        backgroundTimeRef.current = null;

        // Clear timer if countdown reaches 0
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

  // Real-time validation functions
  const validateEmail = (value: string): string => {
    if (!value) return '';
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(value) ? '' : '请输入有效的邮箱地址';
  };

  const validatePhone = (value: string): string => {
    if (!value) return '';
    const phoneRegex = /^1[3-9]\d{9}$/;
    return phoneRegex.test(value) ? '' : '请输入有效的手机号';
  };

  const validatePassword = (value: string): string => {
    if (!value) return '';
    if (value.length < 6) return '密码至少需要6个字符';
    if (value.length < 8) return '建议使用8位以上密码';
    return '';
  };

  const validateDisplayName = (value: string): string => {
    if (!value) return '';
    if (value.trim().length === 0) return '显示名称不能为空';
    if (value.trim().length < 2) return '显示名称至少需要2个字符';
    return '';
  };

  // Input change handlers with real-time validation
  const handleEmailChange = (value: string) => {
    setEmail(value);
    setEmailError(validateEmail(value));
  };

  const handlePhoneChange = (value: string) => {
    setPhone(value);
    setPhoneError(validatePhone(value));
  };

  const handlePasswordChange = (value: string) => {
    setPassword(value);
    setPasswordError(validatePassword(value));
  };

  const handleDisplayNameChange = (value: string) => {
    setDisplayName(value);
    setDisplayNameError(validateDisplayName(value));
  };

  const clearFieldErrors = () => {
    setEmailError('');
    setEmailCodeError('');
    setPhoneError('');
    setCodeError('');
    setPasswordError('');
    setDisplayNameError('');
    setError('');
  };

  const handleSendCode = async () => {
    clearFieldErrors();

    // Phone number validation: Chinese phone number format (11 digits, starts with 1)
    const phoneRegex = /^1[3-9]\d{9}$/;
    if (!phoneRegex.test(phone)) {
      setPhoneError('请输入有效的手机号');
      return;
    }

    setSendingCode(true);

    try {
      await requestSmsCode(phone);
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
      const detail = err.response?.data?.detail?.detail || err.response?.data?.detail;
      if (typeof detail === 'string') {
        setPhoneError(detail);
      } else if (err.response?.data?.detail?.detail) {
        setPhoneError(err.response.data.detail.detail);
      } else {
        setPhoneError('发送验证码失败，请稍后重试');
      }
    } finally {
      setSendingCode(false);
    }
  };

  const handleSendEmailCode = async () => {
    clearFieldErrors();

    // Email validation
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(email)) {
      setEmailError('请输入有效的邮箱地址');
      return;
    }

    setSendingEmailCode(true);

    try {
      await requestEmailCode(email);
      setSnackbarMessage('验证码已发送到您的邮箱');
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
      const detail = err.response?.data?.detail?.detail || err.response?.data?.detail;
      if (typeof detail === 'string') {
        setEmailError(detail);
      } else if (err.response?.data?.detail?.detail) {
        setEmailError(err.response.data.detail.detail);
      } else {
        setEmailError('发送验证码失败，请稍后重试');
      }
    } finally {
      setSendingEmailCode(false);
    }
  };

  const handleRegister = async () => {
    setLoading(true);
    clearFieldErrors();

    try {
      let user;
      if (method === 'email') {
        // Email registration validation with per-field errors
        const emailValidationError = validateEmail(email);
        if (emailValidationError) {
          setEmailError(emailValidationError);
          setLoading(false);
          return;
        }
        if (!emailCode.trim()) {
          setEmailCodeError('请输入验证码');
          setLoading(false);
          return;
        }
        const passwordValidationError = validatePassword(password);
        if (passwordValidationError && password.length < 6) {
          setPasswordError(passwordValidationError);
          setLoading(false);
          return;
        }
        const displayNameValidationError = validateDisplayName(displayName);
        if (displayNameValidationError) {
          setDisplayNameError(displayNameValidationError);
          setLoading(false);
          return;
        }

        user = await registerWithEmail(email, emailCode, password, displayName);
      } else {
        // Phone registration validation with per-field errors
        const phoneValidationError = validatePhone(phone);
        if (phoneValidationError) {
          setPhoneError(phoneValidationError);
          setLoading(false);
          return;
        }
        if (!code.trim()) {
          setCodeError('请输入验证码');
          setLoading(false);
          return;
        }
        const passwordValidationError = validatePassword(password);
        if (passwordValidationError && password.length < 6) {
          setPasswordError(passwordValidationError);
          setLoading(false);
          return;
        }
        const displayNameValidationError = validateDisplayName(displayName);
        if (displayNameValidationError) {
          setDisplayNameError(displayNameValidationError);
          setLoading(false);
          return;
        }

        user = await registerWithPhone(phone, code, password, displayName);
      }

      const completeUser = await getMe();
      setUser(completeUser);

      setSnackbarMessage('注册成功！');
      setSnackbarVisible(true);

      setTimeout(() => {
        router.replace('/(tabs)');
      }, 1500);
    } catch (err: any) {
      // Handle backend error structure: {detail: {code: "XXX", detail: "XXX"}}
      const errorCode = err.response?.data?.detail?.code || err.response?.data?.code;
      const detail = err.response?.data?.detail?.detail || err.response?.data?.detail;

      // Handle specific error codes with user-friendly messages
      if (errorCode === 'PHONE_EXISTS') {
        setPhoneError('该手机号已注册，请直接登录');
      } else if (errorCode === 'EMAIL_EXISTS') {
        setEmailError('该邮箱已注册，请直接登录');
      } else if (errorCode === 'INVALID_SMS_CODE') {
        setCodeError('验证码无效或已过期');
      } else if (errorCode === 'INVALID_EMAIL_CODE') {
        setEmailCodeError('验证码无效或已过期');
      } else if (errorCode === 'WEAK_PASSWORD') {
        setPasswordError('密码强度不足，至少需要8个字符且包含字母和数字');
      } else if (typeof detail === 'string') {
        setError(detail);
      } else if (Array.isArray(detail) && detail.length > 0) {
        const errorMsg = detail[0].msg || 'Validation failed';
        setError(errorMsg);
      } else if (err.response?.data?.detail?.detail) {
        setError(err.response.data.detail.detail);
      } else {
        setError('注册失败，请稍后重试');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={styles.container}>
      <Text variant="headlineMedium" style={styles.title}>
        创建账号
      </Text>

      <SegmentedButtons
        value={method}
        onValueChange={(value: string) => {
          setMethod(value as RegisterMethod);
          clearFieldErrors();
        }}
        buttons={[
          { value: 'email', label: '邮箱注册' },
          { value: 'phone', label: '手机注册' },
        ]}
        style={styles.segmentedButtons}
      />

      {method === 'email' ? (
        <>
          <TextInput
            label="邮箱"
            value={email}
            onChangeText={handleEmailChange}
            autoCapitalize="none"
            keyboardType="email-address"
            style={styles.input}
            error={!!emailError}
          />
          <HelperText type="error" visible={!!emailError}>
            {emailError}
          </HelperText>
          <View style={styles.codeContainer}>
            <TextInput
              label="验证码"
              value={emailCode}
              onChangeText={(value) => {
                setEmailCode(value);
                setEmailCodeError('');
              }}
              keyboardType="number-pad"
              maxLength={4}
              style={[styles.input, styles.codeInput]}
              error={!!emailCodeError}
            />
            <Button
              mode="outlined"
              onPress={handleSendEmailCode}
              disabled={sendingEmailCode || countdown > 0 || !email.includes('@')}
              loading={sendingEmailCode}
              style={styles.codeButton}
            >
              {countdown > 0 ? `${countdown}s` : '获取验证码'}
            </Button>
          </View>
          <HelperText type="error" visible={!!emailCodeError}>
            {emailCodeError}
          </HelperText>
        </>
      ) : (
        <>
          <TextInput
            label="手机号"
            value={phone}
            onChangeText={handlePhoneChange}
            keyboardType="phone-pad"
            maxLength={11}
            style={styles.input}
            error={!!phoneError}
          />
          <HelperText type="error" visible={!!phoneError}>
            {phoneError}
          </HelperText>
          <View style={styles.codeContainer}>
            <TextInput
              label="验证码"
              value={code}
              onChangeText={(value) => {
                setCode(value);
                setCodeError('');
              }}
              keyboardType="number-pad"
              maxLength={6}
              style={[styles.input, styles.codeInput]}
              error={!!codeError}
            />
            <Button
              mode="outlined"
              onPress={handleSendCode}
              disabled={sendingCode || countdown > 0 || phone.length !== 11}
              loading={sendingCode}
              style={styles.codeButton}
            >
              {countdown > 0 ? `${countdown}s` : '获取验证码'}
            </Button>
          </View>
          <HelperText type="error" visible={!!codeError}>
            {codeError}
          </HelperText>
        </>
      )}

      <TextInput
        label="密码"
        value={password}
        onChangeText={handlePasswordChange}
        secureTextEntry
        style={styles.input}
        error={!!passwordError}
      />
      <HelperText type="error" visible={!!passwordError}>
        {passwordError}
      </HelperText>
      <TextInput
        label="显示名称"
        value={displayName}
        onChangeText={handleDisplayNameChange}
        style={styles.input}
        error={!!displayNameError}
      />
      <HelperText type="error" visible={!!displayNameError}>
        {displayNameError}
      </HelperText>

      {error ? <HelperText type="error">{error}</HelperText> : null}

      <Button
        mode="contained"
        onPress={handleRegister}
        loading={loading}
        disabled={loading}
        style={styles.button}
      >
        注册
      </Button>

      <Button
        mode="text"
        onPress={() => router.back()}
        style={styles.link}
      >
        已有账号？登录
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
  segmentedButtons: { marginBottom: 20 },
  input: { marginBottom: 0 },
  codeContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 0,
  },
  codeInput: { flex: 1, marginRight: 8 },
  codeButton: { minWidth: 110 },
  button: { marginTop: 16 },
  link: { marginTop: 8 },
});
