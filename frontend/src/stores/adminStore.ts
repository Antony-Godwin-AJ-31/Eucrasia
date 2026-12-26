import { create } from 'zustand';
import { adminApi, AuditEvent, SystemConfig } from '../lib/api/admin';

interface AdminState {
  auditLogs: AuditEvent[];
  systemConfigs: SystemConfig[];
  isLoading: boolean;
  error: string | null;
  
  fetchAuditLogs: (params?: Record<string, any>) => Promise<void>;
  fetchSystemConfigs: () => Promise<void>;
  updateSystemConfig: (key: string, value: Record<string, any>) => Promise<void>;
}

export const useAdminStore = create<AdminState>((set) => ({
  auditLogs: [],
  systemConfigs: [],
  isLoading: false,
  error: null,

  fetchAuditLogs: async (params) => {
    set({ isLoading: true, error: null });
    try {
      const limit = typeof params === 'object' && params?.limit ? params.limit : 50;
      const logs = await adminApi.getAuditLogs(limit);
      set({ auditLogs: logs });
    } catch (err: any) {
      set({ error: err.response?.data?.detail || 'Failed to fetch audit logs' });
    } finally {
      set({ isLoading: false });
    }
  },

  fetchSystemConfigs: async () => {
    set({ isLoading: true, error: null });
    try {
      const configs = await adminApi.getSystemConfigs();
      set({ systemConfigs: configs });
    } catch (err: any) {
      set({ error: err.response?.data?.detail || 'Failed to fetch system configs' });
    } finally {
      set({ isLoading: false });
    }
  },

  updateSystemConfig: async (key, value) => {
    set({ isLoading: true, error: null });
    try {
      const updated = await adminApi.updateSystemConfig(key, value);
      set((state) => ({
        systemConfigs: state.systemConfigs.map(c => c.config_key === key ? updated : c)
      }));
    } catch (err: any) {
      set({ error: err.response?.data?.detail || 'Failed to update config' });
      throw err;
    } finally {
      set({ isLoading: false });
    }
  }
}));
