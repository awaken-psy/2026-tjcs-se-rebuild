import api from './client';
import { Capsule } from '../types';

export interface CapsuleListResponse {
  items: Capsule[];
  total: number;
  page: number;
  page_size: number;
}

export type SortBy = 'created_at' | 'unlock_at';
export type CapsuleStatus = 'draft' | 'pending' | 'published' | 'unlocked';
export type CapsuleVisibility = 'private' | 'friends' | 'public';
export type UnlockType = 'time' | 'location' | 'none';

/**
 * List user's own capsules with filtering and search support.
 */
export async function listMyCapsules(
  options: {
    status?: CapsuleStatus;
    visibility?: CapsuleVisibility;
    unlock_type?: UnlockType;
    search?: string;
    sort_by?: SortBy;
    page?: number;
    page_size?: number;
  } = {}
): Promise<CapsuleListResponse> {
  const params: Record<string, any> = {
    sort_by: options.sort_by || 'created_at',
    page: options.page || 1,
    page_size: options.page_size || 50,
  };

  // Only add params if they have values
  if (options.status) params.status = options.status;
  if (options.visibility) params.visibility = options.visibility;
  if (options.unlock_type) params.unlock_type = options.unlock_type;
  if (options.search) params.search = options.search;

  const response = await api.get<CapsuleListResponse>('/capsules', { params });
  return response.data;
}

/**
 * Get a single capsule by ID.
 */
export async function getCapsule(capsuleId: number): Promise<Capsule> {
  const response = await api.get<Capsule>(`/capsules/${capsuleId}`);
  return response.data;
}

export interface CapsuleCreateRequest {
  title: string;
  content?: string | null;
  latitude: number;
  longitude: number;
  elevation?: number | null;
  geofence_radius?: number;
  tags?: string[] | null;
  visibility?: CapsuleVisibility;
  unlock_type?: UnlockType;
  unlock_at?: string | null;
}

/**
 * Create a new capsule.
 */
export async function createCapsule(data: CapsuleCreateRequest): Promise<Capsule> {
  const response = await api.post<Capsule>('/capsules', data);
  return response.data;
}

/**
 * Update an existing capsule.
 */
export async function updateCapsule(capsuleId: number, data: Partial<CapsuleCreateRequest>): Promise<Capsule> {
  const response = await api.patch<Capsule>(`/capsules/${capsuleId}`, data);
  return response.data;
}

/**
 * Publish a draft capsule.
 */
export async function publishCapsule(capsuleId: number): Promise<Capsule> {
  const response = await api.post<Capsule>(`/capsules/${capsuleId}/publish`);
  return response.data;
}

/**
 * Delete a capsule (soft delete).
 */
export async function deleteCapsule(capsuleId: number): Promise<{ detail: string; code: string }> {
  const response = await api.delete<{ detail: string; code: string }>(`/capsules/${capsuleId}`);
  return response.data;
}

export interface CapsuleStats {
  capsule_id: number;
  title: string;
  content: string | null;
  views_count: number;
  likes_count: number;
  unlocks_count: number;
  last_viewed_at: string | null;
}

export interface CapsuleStatsResponse {
  items: CapsuleStats[];
  total_capsules: number;
}

/**
 * Get statistics for all capsules owned by the current user.
 */
export async function getCapsuleStats(): Promise<CapsuleStatsResponse> {
  const response = await api.get<CapsuleStatsResponse>('/capsules/stats');
  return response.data;
}

/**
 * Get top-liked capsules owned by the current user.
 */
export async function getTopLikedCapsules(limit: number = 3): Promise<CapsuleStatsResponse> {
  const response = await api.get<CapsuleStatsResponse>('/capsules/top-liked', { params: { limit } });
  return response.data;
}

/**
 * List another user's capsules (only public + friends-visible).
 */
export async function listUserCapsules(
  userId: number,
  options: {
    page?: number;
    page_size?: number;
  } = {}
): Promise<CapsuleListResponse> {
  const params = {
    page: options.page || 1,
    page_size: options.page_size || 100,
  };
  const response = await api.get<CapsuleListResponse>(`/users/${userId}/capsules`, { params });
  return response.data;
}
