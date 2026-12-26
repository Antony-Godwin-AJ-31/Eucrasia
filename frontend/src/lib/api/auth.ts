import { apiClient } from './client';

export const login = async (credentials: { email: string; password: string }) => {
  const { data } = await apiClient.post('/auth/login', credentials);
  return data;
};

export const googleLogin = async (credential: string, role: string = 'practitioner') => {
  const { data } = await apiClient.post('/auth/google-login', { credential, role });
  return data;
};

export const register = async (userData: { email: string; password: string; full_name: string; specialty?: string; gender?: string; languages?: string; consultation_fee?: number; bio?: string; consultation_modes?: string }) => {
  const { data } = await apiClient.post('/auth/register', userData);
  return data;
};

export const logout = async () => {
  const { data } = await apiClient.post('/auth/logout');
  return data;
};

export const getMe = async () => {
  const { data } = await apiClient.get('/auth/me');
  return data;
};

export const requestOtp = async (email: string, role: 'practitioner' | 'caregiver' = 'practitioner') => {
  const { data } = await apiClient.post('/auth/otp/request', { email, role });
  return data;
};

export const verifyOtp = async (email: string, otp: string, role: 'practitioner' | 'caregiver' = 'practitioner') => {
  const { data } = await apiClient.post('/auth/otp/verify', { email, otp, role });
  return data;
};

