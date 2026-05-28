export interface User {
  id: number;
  email?: string | null;
  phone?: string | null;
  display_name: string | null;
  avatar_url: string | null;
  role: 'user' | 'admin';
  created_at: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
}

export interface Capsule {
  id: number;
  title: string;
  content: string | null;
  latitude: number;
  longitude: number;
  tags: string[] | null;
  status: 'draft' | 'pending' | 'published' | 'unlocked';
  visibility: 'private' | 'friends' | 'public';
  unlock_type: 'time' | 'location' | 'none';
  unlock_at: string | null;
  creator_id?: number;
  views_count?: number;
  likes_count?: number;
  unlocks_count?: number;
  geofence_radius?: number;
  created_at: string;
  updated_at: string | null;
}

export interface MapCapsule {
  id: number;
  title: string;
  latitude: number;
  longitude: number;
  tags: string[] | null;
  status: 'published' | 'unlocked';
  unlock_type: 'time' | 'location' | 'none';
}

export interface HeatmapPoint {
  lat: number;
  lng: number;
  intensity: number;
}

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

export type ReportReason = 'SPAM' | 'FALSE_INFO' | 'INAPPROPRIATE' | 'COPYRIGHT' | 'OTHER';

export interface Report {
  id: number;
  capsule_id: number;
  capsule_title: string;
  reporter_id: number;
  reason: ReportReason;
  details: string | null;
  status: 'pending' | 'reviewed' | 'resolved';
  created_at: string;
}

// Friendship types for friend management (D-13, D-14, D-15, D-18)
export type FriendshipStatus = 'pending' | 'accepted' | 'rejected';

export interface UserInfo {
  id: number;
  display_name: string | null;
  avatar_url: string | null;
}

export interface Friendship {
  id: number;
  requester_id: number;
  accepter_id: number;
  status: FriendshipStatus;
  created_at: string;
  user_info?: UserInfo;
}

export interface FriendListResponse {
  items: Friendship[];
  total: number;
  page: number;
  page_size: number;
}
