import api from './client';
import { User } from '../types';

/**
 * Get current user information
 */
export async function getMe(): Promise<User> {
  const response = await api.get<User>('/users/me');
  return response.data;
}

/**
 * Update current user profile
 */
export async function updateMe(data: {
  display_name?: string;
  avatar_url?: string;
}): Promise<User> {
  const response = await api.put<User>('/users/me', data);
  return response.data;
}

/**
 * Get user statistics
 */
export async function getMyStats(): Promise<{
  capsules_created: number;
  capsules_unlocked: number;
  bookmarks_count: number;
  likes_given: number;
}> {
  const response = await api.get('/users/me/stats');
  return response.data;
}

/**
 * Search users by query
 */
export async function searchUsers(query: string): Promise<User[]> {
  const response = await api.get<User[]>('/users/search', {
    params: { q: query },
  });
  return response.data;
}

/**
 * Get public user profile
 */
export async function getUserById(userId: number): Promise<User> {
  const response = await api.get<User>(`/users/${userId}`);
  return response.data;
}
