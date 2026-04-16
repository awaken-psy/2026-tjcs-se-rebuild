import api from './client';
import { MapCapsule, HeatmapPoint } from '../types';

export interface MapCapsulesParams {
  sw_lat: number;
  sw_lng: number;
  ne_lat: number;
  ne_lng: number;
  zoom: number;
  tags?: string;
  status?: 'published' | 'unlocked';
}

export interface MapCapsulesResponse {
  capsules: MapCapsule[];
  total: number;
}

export interface CapsuleSummary {
  id: number;
  title: string;
  tags: string[] | null;
  status: string;
  unlock_type: string;
  visibility: string;
  created_at: string;
  distance_meters: number | null;
  // Interaction data
  likes_count: number;
  comments_count: number;
  is_liked: boolean;
  is_bookmarked: boolean;
}

export interface HeatmapResponse {
  points: HeatmapPoint[];
  updated_at: string | null;
  total_count: number;
}

/**
 * Fetch capsules within bounding box for map display.
 */
export async function getMapCapsules(params: MapCapsulesParams): Promise<MapCapsulesResponse> {
  console.log('[API] getMapCapsules request:', params);
  try {
    const response = await api.get<MapCapsulesResponse>('/map/capsules', { params });
    console.log('[API] getMapCapsules response:', response.status, response.data);
    return response.data;
  } catch (error: any) {
    console.error('[API] getMapCapsules error:', error?.response?.status, error?.response?.data || error?.message);
    throw error;
  }
}

/**
 * Fetch capsule summary for pin tap bottom sheet.
 */
export async function getCapsuleSummary(capsuleId: number): Promise<CapsuleSummary | null> {
  try {
    const response = await api.get<CapsuleSummary>(`/map/capsules/${capsuleId}/summary`);
    return response.data;
  } catch (error: any) {
    if (error.response?.status === 404) {
      return null;
    }
    throw error;
  }
}

/**
 * Fetch precomputed heatmap data for campus capsule density.
 */
export async function getHeatmap(): Promise<HeatmapResponse> {
  const response = await api.get<HeatmapResponse>('/map/heatmap');
  return response.data;
}
