import axios from 'axios';
import { useAuthStore } from '@/stores/authStore';

const api = axios.create({
  baseURL: '/api/v1',
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  const token =
    useAuthStore.getState().accessToken ||
    (typeof window !== 'undefined' ? localStorage.getItem('caregiver_access_token') : null);
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const addDevice = async (deviceData: any) => {
  const response = await api.post('/rhm/devices', deviceData);
  return response.data;
};

export const listDevices = async () => {
  const response = await api.get('/rhm/devices');
  return response.data;
};

export const getDevice = async (deviceId: string) => {
  const response = await api.get(`/rhm/devices/${deviceId}`);
  return response.data;
};

export const updateDeviceStatus = async (deviceId: string, statusData: any) => {
  const response = await api.patch(`/rhm/devices/${deviceId}/status`, statusData);
  return response.data;
};

export const removeDevice = async (deviceId: string) => {
  const response = await api.delete(`/rhm/devices/${deviceId}`);
  return response.data;
};

export const ingestReading = async (readingData: any) => {
  const response = await api.post('/rhm/readings', readingData);
  return response.data;
};

export const ingestBatch = async (batchData: any) => {
  const response = await api.post('/rhm/readings/batch', batchData);
  return response.data;
};

export const getDashboard = async () => {
  const response = await api.get('/rhm/dashboard');
  return response.data;
};

export const getLatestVitals = async () => {
  const response = await api.get('/rhm/vitals/latest');
  return response.data;
};

export const getVitalHistory = async (type: string, days: number = 7) => {
  const response = await api.get(`/rhm/vitals/history?type=${type}&days=${days}`);
  return response.data;
};

export const getMonitoringState = async () => {
  const response = await api.get('/rhm/monitoring');
  return response.data;
};

export const enableMonitoring = async () => {
  const response = await api.post('/rhm/monitoring/enable');
  return response.data;
};

export const disableMonitoring = async () => {
  const response = await api.post('/rhm/monitoring/disable');
  return response.data;
};

export const pauseMonitoring = async (reason: string) => {
  const response = await api.post('/rhm/monitoring/pause', { reason });
  return response.data;
};

export const resumeMonitoring = async () => {
  const response = await api.post('/rhm/monitoring/resume');
  return response.data;
};

export const getPrivacyCenter = async () => {
  const response = await api.get('/rhm/privacy');
  return response.data;
};

export const listConsents = async () => {
  const response = await api.get('/rhm/consents');
  return response.data;
};

export const grantConsent = async (consentData: any) => {
  const response = await api.post('/rhm/consents', consentData);
  return response.data;
};

export const revokeConsent = async (consentId: string) => {
  const response = await api.delete(`/rhm/consents/${consentId}`);
  return response.data;
};

export const listSharings = async () => {
  const response = await api.get('/rhm/sharing');
  return response.data;
};

export const addSharing = async (sharingData: any) => {
  const response = await api.post('/rhm/sharing', sharingData);
  return response.data;
};

export const updateSharing = async (sharingId: string, sharingData: any) => {
  const response = await api.patch(`/rhm/sharing/${sharingId}`, sharingData);
  return response.data;
};

export const removeSharing = async (sharingId: string) => {
  const response = await api.delete(`/rhm/sharing/${sharingId}`);
  return response.data;
};

export const exportHealthData = async () => {
  const response = await api.post('/rhm/privacy/export');
  return response.data;
};

export const requestDataDeletion = async (reason?: string) => {
  const response = await api.post('/rhm/privacy/deletion', { reason });
  return response.data;
};

export const getAccessHistory = async () => {
  const response = await api.get('/rhm/privacy/access-history');
  return response.data;
};

export const getAuditLog = async (page: number = 1, pageSize: number = 20) => {
  const response = await api.get(`/rhm/audit?page=${page}&page_size=${pageSize}`);
  return response.data;
};

export const getEvents = async () => {
  const response = await api.get('/rhm/engine/events');
  return response.data;
};

export const acknowledgeEvent = async (eventId: string) => {
  const response = await api.post(`/rhm/engine/events/${eventId}/acknowledge`);
  return response.data;
};

export const acknowledgeEventAsContact = async (eventId: string, token: string) => {
  const response = await api.post(`/rhm/engine/events/${eventId}/contact-acknowledge?token=${encodeURIComponent(token)}`);
  return response.data;
};

export const getConfig = async () => {
  const response = await api.get('/rhm/engine/config');
  return response.data;
};

export const updateConfig = async (configData: any) => {
  const response = await api.patch('/rhm/engine/config', configData);
  return response.data;
};

export const confirmCheckIn = async (arg1: string, arg2?: string) => {
  const eventId = arg2 ? arg1 : 'current';
  const status = arg2 || arg1;
  const response = await api.post(`/rhm/engine/checkin/confirm?event_id=${eventId}`, { status });
  return response.data;
};

export const confirmFall = async (arg1: string, arg2?: string) => {
  const eventId = arg2 ? arg1 : 'current';
  const status = arg2 || arg1;
  const response = await api.post(`/rhm/engine/fall/confirm?event_id=${eventId}`, { status });
  return response.data;
};

export const getContacts = async () => {
  const response = await api.get('/rhm/engine/contacts');
  return response.data;
};

export const addContact = async (contactData: any) => {
  const response = await api.post('/rhm/engine/contacts', contactData);
  return response.data;
};

export const updateContact = async (contactId: string, contactData: any) => {
  const response = await api.put(`/rhm/engine/contacts/${contactId}`, contactData);
  return response.data;
};

export const deleteContact = async (contactId: string) => {
  const response = await api.delete(`/rhm/engine/contacts/${contactId}`);
  return response.data;
};

export const getBaselines = async () => {
  const response = await api.get('/rhm/engine/baselines');
  return response.data;
};

export const getDailySummary = async (date?: string) => {
  const d = date || new Date().toISOString().split('T')[0];
  const response = await api.get(`/rhm/trends/daily?date=${d}`);
  return response.data;
};

export const getTrends = async (startDate?: string, endDate?: string) => {
  const today = new Date();
  const end = endDate || today.toISOString().split('T')[0];
  const past = new Date(today);
  past.setDate(past.getDate() - 7);
  const start = startDate || past.toISOString().split('T')[0];
  const response = await api.get(`/rhm/trends/window?start_date=${start}&end_date=${end}`);
  return response.data;
};

export const exportPrivacyData = async () => {
  const response = await api.post('/rhm/privacy/export');
  return response.data;
};

export const deletePrivacyData = async () => {
  const response = await api.post('/rhm/privacy/deletion');
  return response.data;
};

export const getAuditLogs = async () => {
  const response = await api.get('/rhm/admin/audit_logs');
  return response.data;
};

export const getSecurityIncidents = async () => {
  const response = await api.get('/rhm/admin/security_events');
  return response.data;
};

export const getPatientRHM = async (patientId: string) => {
  const response = await api.get(`/practitioners/patients/${patientId}/rhm`);
  return response.data;
};

export const generatePairingPin = async () => {
  const response = await api.post('/practitioners/patients/pairing-pin/generate');
  return response.data;
};

export const claimPairingPin = async (pin: string) => {
  const response = await api.post('/practitioners/patients/pairing-pin/claim', { pin });
  return response.data;
};

export const getCaregiverPatients = async () => {
  const response = await api.get('/practitioners/patients/caregiver/patients');
  return response.data;
};

export const generateDeviceIngestToken = async (deviceId: string) => {
  const response = await api.post(`/rhm/devices/${deviceId}/ingest-token`);
  return response.data;
};

export const importHealthExport = async (file: File, deviceId?: string) => {
  const form = new FormData();
  form.append('file', file);
  const url = deviceId ? `/rhm/import?device_id=${encodeURIComponent(deviceId)}` : '/rhm/import';
  const response = await api.post(url, form, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 60000,
  });
  return response.data;
};

export const syncLocation = async (latitude: number, longitude: number, accuracy?: number) => {
  const response = await api.post('/rhm/location', { latitude, longitude, accuracy });
  return response.data;
};

export const acknowledgeAsCaregiver = async (patientId: string, eventId: string) => {
  const response = await api.post(`/practitioners/patients/${patientId}/rhm/events/${eventId}/acknowledge`);
  return response.data;
};

export const updateCaregiverEmergencySetting = async (patientId: string, caregiver_emergency_enabled: boolean) => {
  const response = await api.patch(`/practitioners/patients/${patientId}/emergency-setting`, {
    caregiver_emergency_enabled,
  });
  return response.data;
};

export const triggerCaregiverEmergency = async (patientId: string, reason?: string) => {
  const response = await api.post(`/practitioners/patients/${patientId}/trigger-emergency`, { reason });
  return response.data;
};

export const triggerPatientSOS = async (latitude?: number | null, longitude?: number | null) => {
  const response = await api.post('/rhm/engine/sos', { latitude, longitude });
  return response.data;
};

export const rhmApi = {
  addDevice,
  listDevices,
  getDevice,
  updateDeviceStatus,
  removeDevice,
  ingestReading,
  ingestBatch,
  getDashboard,
  getLatestVitals,
  getVitalHistory,
  getMonitoringState,
  enableMonitoring,
  disableMonitoring,
  pauseMonitoring,
  resumeMonitoring,
  getPrivacyCenter,
  listConsents,
  grantConsent,
  revokeConsent,
  listSharings,
  addSharing,
  updateSharing,
  removeSharing,
  exportHealthData,
  requestDataDeletion,
  getAccessHistory,
  getAuditLog,
  getEvents,
  acknowledgeEvent,
  acknowledgeEventAsContact,
  getConfig,
  updateConfig,
  confirmCheckIn,
  confirmFall,
  getContacts,
  addContact,
  updateContact,
  deleteContact,
  getBaselines,
  getDailySummary,
  getTrends,
  exportPrivacyData,
  deletePrivacyData,
  getAuditLogs,
  getSecurityIncidents,
  getPatientRHM,
  generatePairingPin,
  claimPairingPin,
  getCaregiverPatients,
  generateDeviceIngestToken,
  importHealthExport,
  syncLocation,
  acknowledgeAsCaregiver,
  updateCaregiverEmergencySetting,
  triggerCaregiverEmergency,
  triggerPatientSOS,
};

export default rhmApi;
