import api from './client';

export interface MediaItem {
  id: number;
  capsule_id: number;
  object_key: string;
  content_type: string | null;
  size: number | null;
  order: number;
  created_at: string;
}

export interface MediaListResponse {
  items: MediaItem[];
  total: number;
}

export interface PresignResponse {
  upload_url: string;
  object_key: string;
  expires_at: string;
}

export async function listMedia(capsuleId: number): Promise<MediaListResponse> {
  const res = await api.get<MediaListResponse>(`/media/capsules/${capsuleId}`);
  return res.data;
}

export async function getMediaUrl(mediaId: number): Promise<{ url: string; expires_at: string }> {
  const res = await api.get<{ url: string; expires_at: string }>(`/media/${mediaId}/url`);
  return res.data;
}

export async function presignUpload(
  capsuleId: number,
  filename: string,
  contentType: string
): Promise<PresignResponse> {
  const res = await api.post<PresignResponse>(`/media/capsules/${capsuleId}/presign`, {
    filename,
    content_type: contentType,
  });
  return res.data;
}

export async function confirmUpload(
  capsuleId: number,
  objectKey: string
): Promise<MediaItem> {
  const res = await api.post<MediaItem>(`/media/capsules/${capsuleId}/confirm`, {
    object_key: objectKey,
  });
  return res.data;
}

export async function deleteMedia(mediaId: number): Promise<void> {
  await api.delete(`/media/${mediaId}`);
}
