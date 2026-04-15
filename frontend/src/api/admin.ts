import api from './client';
import type {
  AdminLog,
  AdminUser,
  PaginatedResponse,
  ProcessReportRequest,
  SystemStats,
} from '../types/admin';
import type { Report } from '../types';

// Reports
export async function getPendingReports(
  page: number = 1,
  pageSize: number = 20
): Promise<PaginatedResponse<Report>> {
  const response = await api.get('/api/v1/admin/reports/pending', {
    params: { page, page_size: pageSize },
  });
  return response.data;
}

export async function processReport(
  reportId: number,
  request: ProcessReportRequest
): Promise<void> {
  await api.post(`/api/v1/admin/reports/${reportId}/process`, request);
}

// Users
export async function searchUsers(
  query?: string,
  page: number = 1,
  pageSize: number = 20
): Promise<PaginatedResponse<AdminUser>> {
  const response = await api.get('/api/v1/admin/users', {
    params: { query, page, page_size: pageSize },
  });
  return response.data;
}

export async function banUser(userId: number): Promise<AdminUser> {
  const response = await api.post(`/api/v1/admin/users/${userId}/ban`);
  return response.data;
}

export async function unbanUser(userId: number): Promise<AdminUser> {
  const response = await api.post(`/api/v1/admin/users/${userId}/unban`);
  return response.data;
}

// Statistics
export async function getSystemStats(): Promise<SystemStats> {
  const response = await api.get('/api/v1/admin/stats');
  return response.data;
}

// Logs
export async function getAdminLogs(
  page: number = 1,
  pageSize: number = 20
): Promise<PaginatedResponse<AdminLog>> {
  const response = await api.get('/api/v1/admin/logs', {
    params: { page, page_size: pageSize },
  });
  return response.data;
}
