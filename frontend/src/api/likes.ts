import api from './client';

export interface LikeToggleResponse {
  liked: boolean;
  likes_count: number;
}

export const toggleLike = async (capsuleId: number): Promise<LikeToggleResponse> => {
  const response = await api.post<LikeToggleResponse>(`/likes/${capsuleId}`);
  return response.data;
};
