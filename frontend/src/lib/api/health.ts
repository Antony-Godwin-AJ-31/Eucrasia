import { apiClient } from './client';

export const checkHealth = async () => {
  const { data } = await apiClient.get('/health');
  return data;
};