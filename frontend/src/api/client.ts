import axios from 'axios';
import * as SecureStore from 'expo-secure-store';
import Constants from 'expo-constants';
import { getLogger } from '../utils/logger';
import { useAuthStore } from '../stores/authStore';

const logger = getLogger('APIClient');

const API_URL = Constants.expoConfig?.extra?.apiUrl || 'http://localhost:8000/api/v1';

const api = axios.create({
  baseURL: API_URL,
  timeout: 10000,
  withCredentials: true, // For cookie-based auth
  headers: {
    'Content-Type': 'application/json; charset=utf-8',
  },
});

// Request interceptor: attach JWT from SecureStore and log request
api.interceptors.request.use(
  async (config) => {
    const token = await SecureStore.getItemAsync('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    // 记录请求日志
    const url = config.url || '';
    const method = (config.method || 'GET').toUpperCase();
    logger.apiRequest(method, url, config.data);

    return config;
  },
  (error) => {
    logger.error('Request interceptor error', error);
    return Promise.reject(error);
  }
);

// Response interceptor: handle 401 -> redirect to login and log response
// Note: Cookie refresh is handled by backend, no manual refresh needed
api.interceptors.response.use(
  (response) => {
    // 记录成功响应日志
    const url = response.config.url || '';
    const method = (response.config.method || 'GET').toUpperCase();
    logger.apiResponse(method, url, response.status, response.data);

    return response;
  },
  async (error) => {
    // 记录错误响应日志
    const url = error.config?.url || 'unknown';
    const method = error.config?.method?.toUpperCase() || 'UNKNOWN';
    logger.apiError(method, url, error);

    if (error.response?.status === 401) {
      // Clear tokens and update auth state
      await SecureStore.deleteItemAsync('access_token');
      await SecureStore.deleteItemAsync('refresh_token');
      await SecureStore.deleteItemAsync('user');
      // Update auth store state to trigger navigation
      useAuthStore.getState().setUser(null);
      logger.warn('401 Unauthorized - tokens cleared and auth state updated');
    }
    return Promise.reject(error);
  }
);

export default api;
