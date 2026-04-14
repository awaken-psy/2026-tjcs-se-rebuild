import api from './client';

export type ReportReason = 'SPAM' | 'FALSE_INFO' | 'INAPPROPRIATE' | 'COPYRIGHT' | 'OTHER';

export interface ReportCreate {
  capsule_id: number;
  reason: ReportReason;
  details?: string;
}

export interface Report {
  id: number;
  capsule_id: number;
  capsule_title: string;
  reason: ReportReason;
  details: string | null;
  status: 'pending' | 'reviewed' | 'resolved';
  created_at: string;
}

export const createReport = async (data: ReportCreate): Promise<Report> => {
  const response = await api.post<Report>('/reports', data);
  return response.data;
};

export const getMyReports = async (
  page: number = 1,
  pageSize: number = 20
): Promise<{ items: Report[]; total: number }> => {
  const response = await api.get('/reports/my', {
    params: { page, page_size: pageSize },
  });
  return response.data;
};
