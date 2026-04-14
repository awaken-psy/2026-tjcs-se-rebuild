import api from './client';

export interface BookmarkResponse {
  id: number;
  capsule_id: number;
  user_id: number;
  created_at: string;
}

export interface BookmarkListResponse {
  items: BookmarkResponse[];
  total: number;
  page: number;
  page_size: number;
}

export const createBookmark = async (capsuleId: number): Promise<BookmarkResponse> => {
  const response = await api.post<BookmarkResponse>('/bookmarks', { capsule_id: capsuleId });
  return response.data;
};

export const deleteBookmark = async (capsuleId: number): Promise<void> => {
  await api.delete(`/bookmarks/${capsuleId}`);
};

export const listBookmarks = async (
  page: number = 1,
  pageSize: number = 20
): Promise<BookmarkListResponse> => {
  const response = await api.get<BookmarkListResponse>('/bookmarks', {
    params: { page, page_size: pageSize },
  });
  return response.data;
};

export const checkBookmark = async (capsuleId: number): Promise<{ bookmarked: boolean }> => {
  const response = await api.get<{ bookmarked: boolean }>(`/bookmarks/check/${capsuleId}`);
  return response.data;
};
