import api from './client';
import { User } from '../types';
import * as SecureStore from 'expo-secure-store';

interface AuthResponse {
  id: number;
  email: string;
  phone?: string;
  display_name: string | null;
  role: string;
  created_at: string;
  access_token: string;
  refresh_token: string;
}

async function saveTokens(accessToken: string, refreshToken: string): Promise<void> {
  await SecureStore.setItemAsync('access_token', accessToken);
  await SecureStore.setItemAsync('refresh_token', refreshToken);
}

export async function loginWithEmail(email: string, password: string): Promise<User> {
  const response = await api.post<AuthResponse>('/auth/login', { email, password });

  // Save tokens to SecureStore for React Native
  await saveTokens(response.data.access_token, response.data.refresh_token);

  return {
    id: response.data.id,
    email: response.data.email,
    display_name: response.data.display_name,
    avatar_url: null,
    role: response.data.role as 'user' | 'admin',
    created_at: response.data.created_at,
  };
}

export async function registerWithEmail(
  email: string,
  code: string,
  password: string,
  display_name: string
): Promise<User> {
  const response = await api.post<AuthResponse>('/auth/register/email', {
    email,
    verification_code: code,
    password,
    display_name,
  });

  // Save tokens to SecureStore for React Native
  await saveTokens(response.data.access_token, response.data.refresh_token);

  return {
    id: response.data.id,
    email: response.data.email,
    display_name: response.data.display_name,
    avatar_url: null,
    role: response.data.role as 'user' | 'admin',
    created_at: response.data.created_at,
  };
}

export async function registerWithPhone(
  phone: string,
  code: string,
  password: string,
  display_name: string
): Promise<User> {
  const response = await api.post<AuthResponse>('/auth/register/phone', {
    phone,
    verification_code: code,
    password,
    display_name,
  });

  // Save tokens to SecureStore for React Native
  await saveTokens(response.data.access_token, response.data.refresh_token);

  return {
    id: response.data.id,
    email: response.data.email || null,
    phone: response.data.phone || null,
    display_name: response.data.display_name,
    avatar_url: null,
    role: response.data.role as 'user' | 'admin',
    created_at: response.data.created_at,
  };
}

export async function requestSmsCode(phone: string): Promise<void> {
  await api.post('/auth/sms-code', { phone });
}

export async function requestEmailCode(email: string): Promise<void> {
  await api.post('/auth/email-code', { email });
}

export async function loginWithPhoneAndPassword(
  phone: string,
  password: string
): Promise<User> {
  const response = await api.post<AuthResponse>('/auth/login', { phone, password });

  // Save tokens to SecureStore for React Native
  await saveTokens(response.data.access_token, response.data.refresh_token);

  return {
    id: response.data.id,
    email: response.data.email || null,
    phone: response.data.phone || null,
    display_name: response.data.display_name,
    avatar_url: null,
    role: response.data.role as 'user' | 'admin',
    created_at: response.data.created_at,
  };
}

export async function loginWithPhoneAndCode(
  phone: string,
  code: string
): Promise<User> {
  const response = await api.post<AuthResponse>('/auth/login', {
    phone,
    verification_code: code,
  });

  // Save tokens to SecureStore for React Native
  await saveTokens(response.data.access_token, response.data.refresh_token);

  return {
    id: response.data.id,
    email: response.data.email || null,
    phone: response.data.phone || null,
    display_name: response.data.display_name,
    avatar_url: null,
    role: response.data.role as 'user' | 'admin',
    created_at: response.data.created_at,
  };
}

export async function logout(): Promise<void> {
  try {
    await api.post('/auth/logout');
  } finally {
    // Always clear local tokens
    await SecureStore.deleteItemAsync('access_token');
    await SecureStore.deleteItemAsync('refresh_token');
  }
}

export async function requestPasswordResetCode(
  emailOrPhone: string
): Promise<void> {
  // 判断是邮箱还是手机号
  const isEmail = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(emailOrPhone);
  const isPhone = /^1[3-9]\d{9}$/.test(emailOrPhone);

  if (isEmail) {
    await api.post('/auth/password-reset-code', { email: emailOrPhone });
  } else if (isPhone) {
    await api.post('/auth/password-reset-code', { phone: emailOrPhone });
  } else {
    throw new Error('请输入有效的邮箱或手机号');
  }
}

export async function resetPassword(
  emailOrPhone: string,
  code: string,
  newPassword: string
): Promise<void> {
  // 判断是邮箱还是手机号
  const isEmail = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(emailOrPhone);
  const isPhone = /^1[3-9]\d{9}$/.test(emailOrPhone);

  if (isEmail) {
    await api.post('/auth/password-reset', {
      email: emailOrPhone,
      code,
      new_password: newPassword
    });
  } else if (isPhone) {
    await api.post('/auth/password-reset', {
      phone: emailOrPhone,
      code,
      new_password: newPassword
    });
  } else {
    throw new Error('请输入有效的邮箱或手机号');
  }
}
