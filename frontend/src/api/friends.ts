import api from './client';
import { User } from '../types';

export type FriendshipStatus = 'pending' | 'accepted' | 'rejected';

export interface Friendship {
  id: number;
  requester_id: number;
  accepter_id: number;
  status: FriendshipStatus;
  created_at: string;
  user_info?: UserInfo;
}

export interface UserInfo {
  id: number;
  display_name: string | null;
  avatar_url: string | null;
}

export interface FriendListResponse {
  items: Friendship[];
  total: number;
  page: number;
  page_size: number;
}

/**
 * Send a friend request to another user.
 * Per D-13: Add friend entry points include search user nickname.
 */
export const sendFriendRequest = async (targetUserId: number): Promise<{ status: string }> => {
  const response = await api.post('/friendships', { target_user_id: targetUserId });
  return response.data;
};

/**
 * Accept a friend request.
 * Per D-12: Only accepter can accept.
 */
export const acceptFriendRequest = async (friendshipId: number): Promise<{ status: string }> => {
  const response = await api.post(`/friendships/${friendshipId}/accept`);
  return response.data;
};

/**
 * Reject a friend request.
 * Per D-12: Only accepter can reject.
 */
export const rejectFriendRequest = async (friendshipId: number): Promise<{ status: string }> => {
  const response = await api.post(`/friendships/${friendshipId}/reject`);
  return response.data;
};

/**
 * Get list of accepted friends.
 * Per D-21: Pagination with 20 per page default.
 */
export const getFriends = async (
  page: number = 1,
  pageSize: number = 20
): Promise<FriendListResponse> => {
  const response = await api.get('/friendships', {
    params: { page, page_size: pageSize },
  });
  return response.data;
};

/**
 * Get list of pending friend requests received by current user.
 * Per D-14: Pending request count shows as badge on Friends tab.
 */
export const getFriendRequests = async (
  page: number = 1,
  pageSize: number = 20
): Promise<FriendListResponse> => {
  const response = await api.get('/friendships/requests', {
    params: { page, page_size: pageSize },
  });
  return response.data;
};

/**
 * Remove a friend (silent deletion).
 * Per D-18: Silent deletion - no notification.
 */
export const removeFriend = async (friendshipId: number): Promise<void> => {
  await api.delete(`/friendships/${friendshipId}`);
};

/**
 * Search users by display_name.
 * Per D-13: Search user nickname for adding friends.
 * Per T-07-18: Only display_name searchable, not email (security).
 */
export const searchUsers = async (
  query: string,
  page: number = 1,
  pageSize: number = 20
): Promise<{ items: User[]; total: number; page: number; page_size: number }> => {
  const response = await api.get('/users/search', {
    params: { query, page, page_size: pageSize },
  });
  return response.data;
};
