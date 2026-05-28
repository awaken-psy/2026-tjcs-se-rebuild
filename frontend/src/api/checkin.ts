import api from './client';

export interface UnlockablePreview {
  id: number;
  title: string;
  tags: string[] | null;
  unlock_type: string;
  distance_meters: number;
  geofence_radius: number;
}

export interface UnlockedContent {
  id: number;
  title: string;
  content: string | null;
  latitude: number;
  longitude: number;
  tags: string[] | null;
  visibility: string;
  unlock_type: string;
  creator_id: number | null;
  views_count: number;
  likes_count: number;
  unlocks_count: number;
  created_at: string;
  updated_at: string | null;
}

export interface FailedUnlock {
  capsule_id: number;
  reason: string;
}

export async function checkin(latitude: number, longitude: number): Promise<UnlockablePreview[]> {
  const res = await api.post<{ nearby_unlockable: UnlockablePreview[] }>('/checkin', {
    latitude,
    longitude,
  });
  return res.data.nearby_unlockable;
}

export async function batchUnlock(
  capsuleIds: number[],
  latitude: number,
  longitude: number
): Promise<{ unlocked: UnlockedContent[]; failed: FailedUnlock[] }> {
  const res = await api.post<{ unlocked: UnlockedContent[]; failed: FailedUnlock[] }>('/unlock/batch', {
    capsule_ids: capsuleIds,
    latitude,
    longitude,
  });
  return res.data;
}
