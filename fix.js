
const fs = require('fs');
const content = \import axios from 'axios';
import { useAuthStore } from '@/stores/authStore';

const API_BASE = ''; // Uses relative path so Next.js rewrites it

export const apiClient = axios.create({
  baseURL: '/api/v1',
  withCredentials: true,
  headers: { 'Content-Type': 'application/json' },
});

apiClient.interceptors.request.use((config) => {
  const token = useAuthStore.getState().accessToken;
  if (token && config.headers) {
    config.headers.Authorization = \\\Bearer \\\\\\;
  }
  return config;
});

let isRefreshing = false;
let failedQueue = [];

const processQueue = (error, token = null) => {
  failedQueue.forEach(prom => {
    if (error) {
      prom.reject(error);
    } else {
      prom.resolve(token);
    }
  });
  failedQueue = [];
};

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    const isPractitioner = useAuthStore.getState().isAuthenticated;

    if (error.response?.status === 401 && !originalRequest._retry) {
      if (!isPractitioner) {
        if (typeof window !== 'undefined') {
          window.location.href = '/en'; 
        }
        return Promise.reject(error);
      }

      if (isRefreshing) {
        return new Promise(function(resolve, reject) {
          failedQueue.push({ resolve, reject });
        }).then(token => {
          originalRequest.headers.Authorization = 'Bearer ' + token;
          return apiClient(originalRequest);
        }).catch(err => Promise.reject(err));
      }

      originalRequest._retry = true;
      isRefreshing = true;

      try {
        const { data } = await axios.post('/api/v1/auth/refresh', {}, { withCredentials: true });
        useAuthStore.getState().setAuth(useAuthStore.getState().practitioner, data.access_token);
        originalRequest.headers.Authorization = \\\Bearer \\\\\\;
        processQueue(null, data.access_token);
        return apiClient(originalRequest);
      } catch (refreshError) {
        processQueue(refreshError, null);
        useAuthStore.getState().clearAuth();
        if (typeof window !== 'undefined') {
            window.location.href = '/en/practitioner/login';
        }
        return Promise.reject(refreshError);
      } finally {
        isRefreshing = false;
      }
    }
    
    if (error.response?.data?.detail && typeof error.response.data.detail !== 'string') {
      try {
        if (Array.isArray(error.response.data.detail) && error.response.data.detail[0]?.msg) {
          error.response.data.detail = error.response.data.detail.map((e) => e.msg).join(', ');
        } else {
          error.response.data.detail = JSON.stringify(error.response.data.detail);
        }
      } catch (e) {
        error.response.data.detail = 'An error occurred';
      }
    }
    
    return Promise.reject(error);
  }
);
\;

fs.writeFileSync('frontend/src/lib/api/client.ts', content, 'utf8');
console.log('Done!');

