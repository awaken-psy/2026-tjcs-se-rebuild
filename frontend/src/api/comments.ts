import api from './client';

export interface Comment {
  id: number;
  capsule_id: number;
  user_id: number;
  content: string;
  parent_id: number | null;
  created_at: string;
  user_display_name: string | null;
  user_avatar_url: string | null;
  replies?: Comment[];
}

export interface CommentListResponse {
  items: Comment[];
  total: number;
  page: number;
  page_size: number;
}

export const createComment = async (
  capsuleId: number,
  content: string,
  parentId?: number
): Promise<Comment> => {
  const response = await api.post<Comment>('/comments', {
    capsule_id: capsuleId,
    content,
    parent_id: parentId,
  });
  return response.data;
};

export const getComments = async (
  capsuleId: number,
  sortBy: 'latest' | 'top' = 'latest',
  page: number = 1,
  pageSize: number = 20
): Promise<CommentListResponse> => {
  const response = await api.get<CommentListResponse>('/comments', {
    params: { capsule_id: capsuleId, sort_by: sortBy, page, page_size: pageSize },
  });
  return response.data;
};
