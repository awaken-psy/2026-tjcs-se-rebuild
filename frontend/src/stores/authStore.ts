import { create } from 'zustand';
import * as SecureStore from 'expo-secure-store';
import { User } from '../types';

interface AuthState {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  initialize: () => Promise<void>;
  setUser: (user: User | null) => void;
  logout: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isLoading: true,
  isAuthenticated: false,
  initialize: async () => {
    try {
      const userStr = await SecureStore.getItemAsync('user');
      const accessToken = await SecureStore.getItemAsync('access_token');

      // If no access token, clear all auth data (invalid state)
      if (!accessToken) {
        await SecureStore.deleteItemAsync('user');
        await SecureStore.deleteItemAsync('refresh_token');
        set({ user: null, isLoading: false, isAuthenticated: false });
        return;
      }

      // Both user and token exist - valid auth
      const user = userStr ? JSON.parse(userStr) : null;
      set({ user, isLoading: false, isAuthenticated: !!user });
    } catch (error) {
      console.error('Auth initialize error:', error);
      // Clear everything on error
      try {
        await SecureStore.deleteItemAsync('user');
        await SecureStore.deleteItemAsync('access_token');
        await SecureStore.deleteItemAsync('refresh_token');
      } catch {}
      set({ user: null, isLoading: false, isAuthenticated: false });
    }
  },
  setUser: (user) => {
    if (user) {
      SecureStore.setItemAsync('user', JSON.stringify(user)).catch(err => {
        console.error('Failed to save user to SecureStore:', err);
      });
    } else {
      SecureStore.deleteItemAsync('user').catch(err => {
        console.error('Failed to delete user from SecureStore:', err);
      });
    }
    set({ user, isAuthenticated: !!user });
  },
  logout: async () => {
    await SecureStore.deleteItemAsync('access_token');
    await SecureStore.deleteItemAsync('refresh_token');
    await SecureStore.deleteItemAsync('user');
    set({ user: null, isAuthenticated: false });
  },
}));
