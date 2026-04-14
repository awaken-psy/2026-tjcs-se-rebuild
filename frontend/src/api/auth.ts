import api from './client';
import { User } from '../types';

interface LoginResponse {
  id: number;
  email: string;
  display_name: string | null;
  role: string;
  created_at: string;
}

export async function loginWithEmail(email: string, password: string): Promise<User> {
  const response = await api.post<LoginResponse>('/auth/login', { email, password });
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
  const response = await api.post<LoginResponse>('/auth/register/email', {
    email,
    password,
    display_name,
  });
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
  await api.post('/auth/logout');
}
