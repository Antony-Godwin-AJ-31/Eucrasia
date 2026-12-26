import { create } from 'zustand';
import {
  RHMDashboard,
  RHMDevice,
  RHMConsent,
  RHMSharing,
  MonitoringState,
  PrivacyCenter,
  RHMAuditEntry,
  DataExportResult,
  DataDeletionResult,
  RHMEvent,
  RHMEmergencyContact,
  RHMConfig,
  RHMBaseline,
  RHMTrend
} from '@/types/rhm';
import * as rhmApi from '@/lib/api/rhm';

interface RHMState {
  // Data
  dashboard: RHMDashboard | null;
  devices: RHMDevice[];
  consents: RHMConsent[];
  sharings: RHMSharing[];
  monitoringState: MonitoringState | null;
  privacyCenter: PrivacyCenter | null;
  auditLog: RHMAuditEntry[];
  
  // Phase 2 Data
  events: RHMEvent[];
  contacts: RHMEmergencyContact[];
  config: RHMConfig | null;
  baselines: RHMBaseline[];
  
  // Loading states
  isDashboardLoading: boolean;
  isDevicesLoading: boolean;
  isConsentsLoading: boolean;
  isEventsLoading: boolean;
  isContactsLoading: boolean;
  isConfigLoading: boolean;
  isBaselinesLoading: boolean;
  
  // Error states
  dashboardError: string | null;
  devicesError: string | null;
  eventsError: string | null;
  contactsError: string | null;
  configError: string | null;
  baselinesError: string | null;
  
  // Actions - Dashboard
  fetchDashboard: () => Promise<void>;
  
  // Actions - Devices
  fetchDevices: () => Promise<void>;
  addDevice: (data: any) => Promise<RHMDevice>;
  removeDevice: (deviceId: string) => Promise<void>;
  updateDeviceStatus: (deviceId: string, data: any) => Promise<void>;
  
  // Actions - Monitoring
  fetchMonitoringState: () => Promise<void>;
  enableMonitoring: () => Promise<void>;
  disableMonitoring: () => Promise<void>;
  pauseMonitoring: (reason: string) => Promise<void>;
  resumeMonitoring: () => Promise<void>;
  
  // Actions - Consent
  fetchConsents: () => Promise<void>;
  grantConsent: (data: { data_category: string; purpose: string }) => Promise<void>;
  revokeConsent: (consentId: string) => Promise<void>;
  
  // Actions - Sharing
  fetchSharings: () => Promise<void>;
  addSharing: (data: any) => Promise<void>;
  updateSharing: (sharingId: string, data: any) => Promise<void>;
  removeSharing: (sharingId: string) => Promise<void>;
  
  // Actions - Privacy
  fetchPrivacyCenter: () => Promise<void>;
  exportHealthData: () => Promise<DataExportResult>;
  requestDataDeletion: (reason?: string) => Promise<DataDeletionResult>;

  // Phase 2 Actions
  fetchEvents: () => Promise<void>;
  acknowledgeEvent: (eventId: string) => Promise<void>;
  fetchConfig: () => Promise<void>;
  updateConfig: (data: any) => Promise<void>;
  confirmCheckIn: (status: 'OK' | 'HELP') => Promise<void>;
  confirmFall: (status: 'OK' | 'HELP') => Promise<void>;
  fetchContacts: () => Promise<void>;
  addContact: (data: any) => Promise<void>;
  updateContact: (id: string, data: any) => Promise<void>;
  deleteContact: (id: string) => Promise<void>;
  fetchBaselines: () => Promise<void>;
  
  // Phase 3 Data
  dailySummary: string | null;
  trends: RHMTrend[];

  // Phase 3 Actions
  fetchDailySummary: () => Promise<void>;
  fetchTrends: (period: string) => Promise<void>;
  exportData: () => Promise<void>;
  requestDeletion: () => Promise<void>;
  
  // Reset
  reset: () => void;
}

const initialState = {
  dashboard: null,
  devices: [],
  consents: [],
  sharings: [],
  monitoringState: null,
  privacyCenter: null,
  auditLog: [],
  events: [],
  contacts: [],
  config: null,
  baselines: [],
  dailySummary: null,
  trends: [],
  isDashboardLoading: false,
  isDevicesLoading: false,
  isConsentsLoading: false,
  isEventsLoading: false,
  isContactsLoading: false,
  isConfigLoading: false,
  isBaselinesLoading: false,
  dashboardError: null,
  devicesError: null,
  eventsError: null,
  contactsError: null,
  configError: null,
  baselinesError: null,
};

export const useRHMStore = create<RHMState>((set, get) => ({
  ...initialState,

  fetchDashboard: async () => {
    set({ isDashboardLoading: !get().dashboard, dashboardError: null });
    try {
      const dashboard = await rhmApi.getDashboard();
      set({ dashboard });
    } catch (error: any) {
      set({ dashboardError: error?.message || 'Failed to fetch dashboard' });
    } finally {
      set({ isDashboardLoading: false });
    }
  },

  fetchDevices: async () => {
    set({ isDevicesLoading: true, devicesError: null });
    try {
      const devices = await rhmApi.listDevices();
      set({ devices });
    } catch (error: any) {
      set({ devicesError: error?.message || 'Failed to fetch devices' });
    } finally {
      set({ isDevicesLoading: false });
    }
  },

  addDevice: async (data: any) => {
    set({ isDevicesLoading: true, devicesError: null });
    try {
      const newDevice = await rhmApi.addDevice(data);
      set((state) => ({ devices: [...state.devices, newDevice] }));
      return newDevice;
    } catch (error: any) {
      set({ devicesError: error?.message || 'Failed to add device' });
      throw error;
    } finally {
      set({ isDevicesLoading: false });
    }
  },

  removeDevice: async (deviceId: string) => {
    set({ isDevicesLoading: true, devicesError: null });
    try {
      await rhmApi.removeDevice(deviceId);
      set((state) => ({
        devices: state.devices.filter((d) => d.id !== deviceId),
      }));
    } catch (error: any) {
      set({ devicesError: error?.message || 'Failed to remove device' });
    } finally {
      set({ isDevicesLoading: false });
    }
  },

  updateDeviceStatus: async (deviceId: string, data: any) => {
    set({ isDevicesLoading: true, devicesError: null });
    try {
      const updatedDevice = await rhmApi.updateDeviceStatus(deviceId, data);
      set((state) => ({
        devices: state.devices.map((d) => (d.id === deviceId ? { ...d, ...updatedDevice } : d)),
      }));
    } catch (error: any) {
      set({ devicesError: error?.message || 'Failed to update device status' });
    } finally {
      set({ isDevicesLoading: false });
    }
  },

  fetchMonitoringState: async () => {
    try {
      const monitoringState = await rhmApi.getMonitoringState();
      set({ monitoringState });
    } catch (error: any) {
      console.error('Failed to fetch monitoring state', error);
    }
  },

  enableMonitoring: async () => {
    try {
      const monitoringState = await rhmApi.enableMonitoring();
      set({ monitoringState });
    } catch (error: any) {
      console.error('Failed to enable monitoring', error);
    }
  },

  disableMonitoring: async () => {
    try {
      const monitoringState = await rhmApi.disableMonitoring();
      set({ monitoringState });
    } catch (error: any) {
      console.error('Failed to disable monitoring', error);
    }
  },

  pauseMonitoring: async (reason: string) => {
    try {
      const monitoringState = await rhmApi.pauseMonitoring(reason);
      set({ monitoringState });
    } catch (error: any) {
      console.error('Failed to pause monitoring', error);
    }
  },

  resumeMonitoring: async () => {
    try {
      const monitoringState = await rhmApi.resumeMonitoring();
      set({ monitoringState });
    } catch (error: any) {
      console.error('Failed to resume monitoring', error);
    }
  },

  fetchConsents: async () => {
    set({ isConsentsLoading: true });
    try {
      const consents = await rhmApi.listConsents();
      set({ consents });
    } catch (error: any) {
      console.error('Failed to fetch consents', error);
    } finally {
      set({ isConsentsLoading: false });
    }
  },

  grantConsent: async (data: { data_category: string; purpose: string }) => {
    set({ isConsentsLoading: true });
    try {
      await rhmApi.grantConsent(data);
      await get().fetchConsents();
    } catch (error: any) {
      console.error('Failed to grant consent', error);
    } finally {
      set({ isConsentsLoading: false });
    }
  },

  revokeConsent: async (consentId: string) => {
    set({ isConsentsLoading: true });
    try {
      await rhmApi.revokeConsent(consentId);
      await get().fetchConsents();
    } catch (error: any) {
      console.error('Failed to revoke consent', error);
    } finally {
      set({ isConsentsLoading: false });
    }
  },

  fetchSharings: async () => {
    try {
      const sharings = await rhmApi.listSharings();
      set({ sharings });
    } catch (error: any) {
      console.error('Failed to fetch sharings', error);
    }
  },

  addSharing: async (data: any) => {
    try {
      await rhmApi.addSharing(data);
      await get().fetchSharings();
    } catch (error: any) {
      console.error('Failed to add sharing', error);
    }
  },

  updateSharing: async (sharingId: string, data: any) => {
    try {
      await rhmApi.updateSharing(sharingId, data);
      await get().fetchSharings();
    } catch (error: any) {
      console.error('Failed to update sharing', error);
    }
  },

  removeSharing: async (sharingId: string) => {
    try {
      await rhmApi.removeSharing(sharingId);
      await get().fetchSharings();
    } catch (error: any) {
      console.error('Failed to remove sharing', error);
    }
  },

  fetchPrivacyCenter: async () => {
    try {
      const privacyCenter = await rhmApi.getPrivacyCenter();
      set({ privacyCenter });
    } catch (error: any) {
      console.error('Failed to fetch privacy center', error);
    }
  },

  exportHealthData: async () => {
    try {
      const result = await rhmApi.exportHealthData();
      return result;
    } catch (error: any) {
      console.error('Failed to export health data', error);
      throw error;
    }
  },

  requestDataDeletion: async (reason?: string) => {
    try {
      const result = await rhmApi.requestDataDeletion(reason);
      return result;
    } catch (error: any) {
      console.error('Failed to request data deletion', error);
      throw error;
    }
  },

  fetchEvents: async () => {
    set({ isEventsLoading: true, eventsError: null });
    try {
      const events = await rhmApi.getEvents();
      set({ events });
    } catch (error: any) {
      set({ eventsError: error?.message || 'Failed to fetch events' });
    } finally {
      set({ isEventsLoading: false });
    }
  },

  acknowledgeEvent: async (eventId: string) => {
    try {
      await rhmApi.acknowledgeEvent(eventId);
      await get().fetchEvents();
    } catch (error: any) {
      console.error('Failed to acknowledge event', error);
    }
  },

  fetchConfig: async () => {
    set({ isConfigLoading: true, configError: null });
    try {
      const config = await rhmApi.getConfig();
      set({ config });
    } catch (error: any) {
      set({ configError: error?.message || 'Failed to fetch config' });
    } finally {
      set({ isConfigLoading: false });
    }
  },

  updateConfig: async (data: any) => {
    try {
      await rhmApi.updateConfig(data);
      await get().fetchConfig();
    } catch (error: any) {
      console.error('Failed to update config', error);
    }
  },

  confirmCheckIn: async (status: 'OK' | 'HELP') => {
    try {
      await rhmApi.confirmCheckIn(status);
    } catch (error: any) {
      console.error('Failed to confirm check in', error);
    }
  },

  confirmFall: async (status: 'OK' | 'HELP') => {
    try {
      await rhmApi.confirmFall(status);
    } catch (error: any) {
      console.error('Failed to confirm fall', error);
    }
  },

  fetchContacts: async () => {
    set({ isContactsLoading: true, contactsError: null });
    try {
      const contacts = await rhmApi.getContacts();
      set({ contacts });
    } catch (error: any) {
      set({ contactsError: error?.message || 'Failed to fetch contacts' });
    } finally {
      set({ isContactsLoading: false });
    }
  },

  addContact: async (data: any) => {
    try {
      await rhmApi.addContact(data);
      await get().fetchContacts();
    } catch (error: any) {
      console.error('Failed to add contact', error);
      throw error;
    }
  },

  updateContact: async (id: string, data: any) => {
    try {
      await rhmApi.updateContact(id, data);
      await get().fetchContacts();
    } catch (error: any) {
      console.error('Failed to update contact', error);
      throw error;
    }
  },

  deleteContact: async (id: string) => {
    try {
      await rhmApi.deleteContact(id);
      await get().fetchContacts();
    } catch (error: any) {
      console.error('Failed to delete contact', error);
      throw error;
    }
  },

  fetchBaselines: async () => {
    set({ isBaselinesLoading: true, baselinesError: null });
    try {
      const baselines = await rhmApi.getBaselines();
      set({ baselines });
    } catch (error: any) {
      set({ baselinesError: error?.message || 'Failed to fetch baselines' });
    } finally {
      set({ isBaselinesLoading: false });
    }
  },

  fetchDailySummary: async () => {
    try {
      const dailySummary = await rhmApi.getDailySummary();
      set({ dailySummary });
    } catch (error: any) {
      console.error('Failed to fetch daily summary', error);
    }
  },

  fetchTrends: async (period: string) => {
    try {
      const trends = await rhmApi.getTrends(period);
      set({ trends });
    } catch (error: any) {
      console.error('Failed to fetch trends', error);
    }
  },

  exportData: async () => {
    try {
      const data = await rhmApi.exportPrivacyData();
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'privacy_data_export.json';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (error: any) {
      console.error('Failed to export data', error);
    }
  },

  requestDeletion: async () => {
    try {
      await rhmApi.deletePrivacyData();
    } catch (error: any) {
      console.error('Failed to request deletion', error);
    }
  },

  reset: () => set(initialState),
}));
