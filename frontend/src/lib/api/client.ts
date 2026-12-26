import axios from 'axios';
import { useAuthStore } from '@/stores/authStore';

export const apiClient = axios.create({
  baseURL: '/api/v1',
  withCredentials: true,
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' },
});

apiClient.interceptors.request.use((config) => {
  if (config.headers && !config.headers.Authorization) {
    const url = config.url || '';
    let token: string | null = null;

    if (url.includes('/delivery-partners') || /\/pharmacy\/orders\/[^/]+\/verify-/.test(url)) {
      token = typeof window !== 'undefined' ? localStorage.getItem('partner_access_token') : null;
    } else if (url.includes('/practitioners/patients')) {
      token =
        useAuthStore.getState().accessToken ||
        (typeof window !== 'undefined' ? localStorage.getItem('caregiver_access_token') : null);
    } else {
      token = useAuthStore.getState().accessToken;
    }

    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

let isRefreshing = false;
let failedQueue: Array<{ resolve: (val?: any) => void; reject: (err?: any) => void }> = [];

const processQueue = (error: any, token: string | null = null) => {
  failedQueue.forEach((prom) => {
    if (error) {
      prom.reject(error);
    } else {
      prom.resolve(token);
    }
  });
  failedQueue = [];
};

const PATIENT_AUTO_INIT_PREFIXES = [
  '/consultations',
  '/pharmacy',
  '/rhm',
  '/virtual-consultations',
  '/bookings',
  '/session',
];

const NO_SESSION_HIJACK_PREFIXES = [
  '/auth/',
  '/delivery-partners',
  '/practitioners/patients/caregiver',
  '/practitioners/patients/pairing-pin/claim',
  '/cases',
];

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config || {};
    const url: string = originalRequest.url || '';
    const isPractitioner = useAuthStore.getState().isAuthenticated;

    const skipHijack = NO_SESSION_HIJACK_PREFIXES.some((prefix) => url.includes(prefix));
    const isPatientRoute = !skipHijack && PATIENT_AUTO_INIT_PREFIXES.some((prefix) => url.includes(prefix));

    if (error.response?.status === 401 && !originalRequest._retry) {
      if (!isPractitioner && isPatientRoute) {
        if (isRefreshing) {
          return new Promise((resolve, reject) => {
            failedQueue.push({ resolve, reject });
          })
            .then(() => apiClient(originalRequest))
            .catch((err) => Promise.reject(err));
        }

        originalRequest._retry = true;
        isRefreshing = true;

        try {
          await axios.post('/api/v1/session/init', {}, { withCredentials: true });
          processQueue(null, null);
          return apiClient(originalRequest);
        } catch (sessionError) {
          processQueue(sessionError, null);
          return Promise.reject(sessionError);
        } finally {
          isRefreshing = false;
        }
      }

      if (isPractitioner && !url.includes('/auth/refresh')) {
        if (isRefreshing) {
          return new Promise((resolve, reject) => {
            failedQueue.push({ resolve, reject });
          })
            .then((token) => {
              originalRequest.headers.Authorization = 'Bearer ' + token;
              return apiClient(originalRequest);
            })
            .catch((err) => Promise.reject(err));
        }

        originalRequest._retry = true;
        isRefreshing = true;

        try {
          const { data } = await axios.post('/api/v1/auth/refresh', {}, { withCredentials: true });
          const practitioner = useAuthStore.getState().practitioner;
          if (practitioner && data?.access_token) {
            useAuthStore.getState().setAuth(practitioner, data.access_token);
            originalRequest.headers.Authorization = `Bearer ${data.access_token}`;
            processQueue(null, data.access_token);
            return apiClient(originalRequest);
          }
          throw new Error('Refresh failed');
        } catch (refreshError) {
          processQueue(refreshError, null);
          useAuthStore.getState().clearAuth();
          if (typeof window !== 'undefined' && window.location.pathname.includes('/practitioner')) {
            window.location.href = '/en/practitioner/login';
          }
          return Promise.reject(refreshError);
        } finally {
          isRefreshing = false;
        }
      }
    }

    if (error.response?.data?.detail && typeof error.response.data.detail !== 'string') {
      try {
        if (Array.isArray(error.response.data.detail) && error.response.data.detail[0]?.msg) {
          error.response.data.detail = error.response.data.detail.map((e: any) => e.msg).join(', ');
        } else {
          error.response.data.detail = JSON.stringify(error.response.data.detail);
        }
      } catch {
        error.response.data.detail = 'An error occurred';
      }
    }

    return Promise.reject(error);
  }
);
