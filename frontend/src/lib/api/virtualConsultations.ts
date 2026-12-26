import axios from 'axios';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
  withCredentials: true,
  headers: { 'Content-Type': 'application/json' },
});

export interface VCRequest {
  id: string;
  consultation_id: string;
  patient_session_id: string;
  requested_specialty: string;
  ai_recommended_specialty: string | null;
  preferred_date: string | null;
  preferred_time_window: string | null;
  status: 'OPEN' | 'ACCEPTED' | 'IN_PROGRESS' | 'COMPLETED' | 'CANCELLED';
  assigned_practitioner_id: string | null;
  assigned_practitioner_name: string | null;
  assessment_summary: string | null;
  urgency_level: string;
  created_at: string;
  updated_at: string;
}

export interface CreateVCRequestBody {
  consultation_id: string;
  requested_specialty: string;
  ai_recommended_specialty?: string;
  preferred_date?: string;
  preferred_time_window?: string;
  assessment_summary?: string;
  urgency_level?: string;
}

export const createVirtualConsultationRequest = async (body: CreateVCRequestBody): Promise<VCRequest> => {
  const response = await api.post<VCRequest>('/virtual-consultations/', body);
  return response.data;
};

export const getVirtualConsultationRequest = async (requestId: string): Promise<VCRequest> => {
  const response = await api.get<VCRequest>(`/virtual-consultations/${requestId}`);
  return response.data;
};

export const cancelVirtualConsultationRequest = async (requestId: string): Promise<void> => {
  await api.delete(`/virtual-consultations/${requestId}`);
};

export const listOpenVCRequests = async (): Promise<VCRequest[]> => {
  const response = await api.get<VCRequest[]>('/virtual-consultations/open');
  return response.data;
};

export const listMyAcceptedVCRequests = async (): Promise<VCRequest[]> => {
  const response = await api.get<VCRequest[]>('/virtual-consultations/my-accepted');
  return response.data;
};

export const claimVCRequest = async (requestId: string): Promise<VCRequest> => {
  const response = await api.post<VCRequest>(`/virtual-consultations/${requestId}/claim`);
  return response.data;
};

export const updateVCRequestStatus = async (requestId: string, status: string): Promise<VCRequest> => {
  const response = await api.patch<VCRequest>(`/virtual-consultations/${requestId}/status`, { status });
  return response.data;
};
