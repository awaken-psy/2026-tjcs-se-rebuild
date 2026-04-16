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

export async function registerWithEmail(email: string, password: string, display_name: string): Promise<User> {
  const response = await api.post<AuthResponse>('/auth/register/email', {
    email,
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

export async function logout(): Promise<void> {
  try {
    await api.post('/auth/logout');
  } finally {
    // Always clear local tokens
    await SecureStore.deleteItemAsync('access_token');
    await SecureStore.deleteItemAsync('refresh_token');
  }
}
