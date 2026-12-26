import { apiClient } from './client';

export const initSession = async (): Promise<string> => {
  const { data } = await apiClient.post('/session/init');
  return data.session_id;
};

export const getSessionMe = async () => {
  const { data } = await apiClient.get('/session/me');
  return data;
};

export const deleteSession = async () => {
  const { data } = await apiClient.delete('/session');
  return data;
};