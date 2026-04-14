export interface User {
  id: number;
  email: string;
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
  reason: ReportReason;
  details: string | null;
  status: 'pending' | 'reviewed' | 'resolved';
  created_at: string;
}
