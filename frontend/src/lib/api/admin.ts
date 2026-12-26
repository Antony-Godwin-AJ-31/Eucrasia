import { apiClient as api } from './client';

export interface AuditEvent {
  id: string;
  event_type: string;
  actor_id: string | null;
  actor_type: string | null;
  target_type: string | null;
  target_id: string | null;
  resource: string | null;
  action: string | null;
  previous_value: Record<string, any> | null;
  new_value: Record<string, any> | null;
  ip_address: string | null;
  created_at: string;
}

export interface SystemConfig {
  id: string;
  config_key: string;
  config_value: Record<string, any> | null;
  description: string | null;
  updated_at: string;
}

export const adminApi = {
  // MFA
  setupMfa: async () => {
    const { data } = await api.post('/super-admin/mfa/setup');
    return data;
  },
  enableMfa: async (totpCode: string) => {
    const { data } = await api.post('/super-admin/mfa/enable', { totp_code: totpCode });
    return data;
  },
  verifyMfaLogin: async (totpCode: string) => {
    const { data } = await api.post('/auth/super-admin/verify-mfa', null, { params: { mfa_code: totpCode } });
    return data;
  },

  // User Management
  updateUserRole: async (userId: string, role: string) => {
    const { data } = await api.put(`/super-admin/users/${userId}/role`, { role });
    return data;
  },

  // System Configuration
  getConfigs: async (): Promise<Record<string, SystemConfig>> => {
    const { data } = await api.get('/super-admin/configs');
    return data;
  },
  getSystemConfigs: async (): Promise<any> => {
    const { data } = await api.get('/super-admin/configs');
    return Array.isArray(data) ? data : Object.values(data);
  },
  updateConfig: async (key: string, configValue: Record<string, any>) => {
    const { data } = await api.put(`/super-admin/configs/${key}`, { config_value: configValue });
    return data;
  },
  updateSystemConfig: async (key: string, configValue: Record<string, any>) => {
    const { data } = await api.put(`/super-admin/configs/${key}`, { config_value: configValue });
    return data;
  },

  // Audit Logs
  getAuditLogs: async (limitOrParams: number | { limit?: number } = 50): Promise<AuditEvent[]> => {
    const limit = typeof limitOrParams === 'number' ? limitOrParams : (limitOrParams?.limit || 50);
    const { data } = await api.get('/super-admin/audit', { params: { limit } });
    return data;
  }
};

export default adminApi;
