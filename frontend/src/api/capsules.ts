import api from './client';
import { Capsule } from '../types';

export interface CapsuleListResponse {
  items: Capsule[];
  total: number;
  page: number;
  page_size: number;
}

export type SortBy = 'created_at' | 'unlock_at';

/**
 * List user's own capsules with sort_by support (D-20).
 * Default sort is created_at (D-19).
 */
export async function listMyCapsules(
  options: {
    status?: 'draft' | 'pending' | 'published' | 'unlocked';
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
  if (options.status) {
    params.status = options.status;
  }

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
