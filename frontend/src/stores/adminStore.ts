import { create } from 'zustand';
import * as adminApi from '../api/admin';
import type {
  AdminLog,
  AdminUser,
  ProcessReportRequest,
  SystemStats,
} from '../types/admin';
import type { Report } from '../types';

interface AdminState {
  // Reports
  pendingReports: Report[];
  reportsTotal: number;
  reportsPage: number;
  isLoadingReports: boolean;

  // Users
  users: AdminUser[];
  usersTotal: number;
  usersPage: number;
  isLoadingUsers: boolean;

  // Stats
  stats: SystemStats | null;
  isLoadingStats: boolean;

  // Logs
  logs: AdminLog[];
  logsTotal: number;
  logsPage: number;
  isLoadingLogs: boolean;

  // Error state
  error: string | null;

  // Actions
  fetchPendingReports: (page?: number) => Promise<void>;
  processReport: (reportId: number, request: ProcessReportRequest) => Promise<void>;
  searchUsers: (query?: string, page?: number) => Promise<void>;
  banUser: (userId: number) => Promise<void>;
  unbanUser: (userId: number) => Promise<void>;
  fetchStats: () => Promise<void>;
  fetchLogs: (page?: number) => Promise<void>;
  clearError: () => void;
}

export const useAdminStore = create<AdminState>((set, get) => ({
  // Initial state
  pendingReports: [],
  reportsTotal: 0,
  reportsPage: 1,
  isLoadingReports: false,

  users: [],
  usersTotal: 0,
  usersPage: 1,
  isLoadingUsers: false,

  stats: null,
  isLoadingStats: false,

  logs: [],
  logsTotal: 0,
  logsPage: 1,
  isLoadingLogs: false,

  error: null,

  // Actions
  fetchPendingReports: async (page = 1) => {
    set({ isLoadingReports: true, error: null });
    try {
      const response = await adminApi.getPendingReports(page);
      set({
        pendingReports: response.items,
        reportsTotal: response.total,
        reportsPage: page,
        isLoadingReports: false,
      });
    } catch (err: any) {
      set({
        error: err.response?.data?.detail || 'Failed to fetch reports',
        isLoadingReports: false,
      });
    }
  },

  processReport: async (reportId, request) => {
    set({ error: null });
    try {
      await adminApi.processReport(reportId, request);
      // Refresh reports list
      await get().fetchPendingReports(get().reportsPage);
    } catch (err: any) {
      set({
        error: err.response?.data?.detail || 'Failed to process report',
      });
      throw err;
    }
  },

  searchUsers: async (query, page = 1) => {
    set({ isLoadingUsers: true, error: null });
    try {
      const response = await adminApi.searchUsers(query, page);
      set({
        users: response.items,
        usersTotal: response.total,
        usersPage: page,
        isLoadingUsers: false,
      });
    } catch (err: any) {
      set({
        error: err.response?.data?.detail || 'Failed to search users',
        isLoadingUsers: false,
      });
    }
  },

  banUser: async (userId) => {
    set({ error: null });
    try {
      await adminApi.banUser(userId);
      // Refresh users list
      await get().searchUsers(undefined, get().usersPage);
    } catch (err: any) {
      set({
        error: err.response?.data?.detail || 'Failed to ban user',
      });
      throw err;
    }
  },

  unbanUser: async (userId) => {
    set({ error: null });
    try {
      await adminApi.unbanUser(userId);
      // Refresh users list
      await get().searchUsers(undefined, get().usersPage);
    } catch (err: any) {
      set({
        error: err.response?.data?.detail || 'Failed to unban user',
      });
      throw err;
    }
  },

  fetchStats: async () => {
    set({ isLoadingStats: true, error: null });
    try {
      const stats = await adminApi.getSystemStats();
      set({ stats, isLoadingStats: false });
    } catch (err: any) {
      set({
        error: err.response?.data?.detail || 'Failed to fetch stats',
        isLoadingStats: false,
      });
    }
  },

  fetchLogs: async (page = 1) => {
    set({ isLoadingLogs: true, error: null });
    try {
      const response = await adminApi.getAdminLogs(page);
      set({
        logs: response.items,
        logsTotal: response.total,
        logsPage: page,
        isLoadingLogs: false,
      });
    } catch (err: any) {
      set({
        error: err.response?.data?.detail || 'Failed to fetch logs',
        isLoadingLogs: false,
      });
    }
  },

  clearError: () => set({ error: null }),
}));
