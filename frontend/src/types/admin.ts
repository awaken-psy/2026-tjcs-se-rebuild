// Admin action types per D-19
export type AdminActionType =
  | 'report_dismiss'
  | 'report_confirm_capsule_delete'
  | 'report_confirm_user_warn'
  | 'report_confirm_user_ban'
  | 'user_ban'
  | 'user_unban';

// Process report request
export interface ProcessReportRequest {
  action: 'dismiss' | 'confirm';
  delete_capsule?: boolean;
  warn_creator?: boolean;
  ban_creator?: boolean;
}

// Admin log entry
export interface AdminLog {
  id: number;
  admin_id: number;
  admin_name: string | null;
  action_type: AdminActionType;
  target_type: string;
  target_id: number;
  created_at: string;
}

// User for admin management
export interface AdminUser {
  id: number;
  display_name: string | null;
  email: string;
  phone: string | null;
  created_at: string;
  is_active: boolean;
}

// System statistics
export interface SystemStats {
  total_users: number;
  total_capsules: number;
  daily_active_users: number;
  daily_unlock_events: number;
}

// Paginated responses
export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}
