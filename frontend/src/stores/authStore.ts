import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { PractitionerInfo } from '@/types/auth';

interface AuthState {
  practitioner: PractitionerInfo | null;
  accessToken: string | null;
  isAuthenticated: boolean;
  setAuth: (practitioner: PractitionerInfo, token: string) => void;
  clearAuth: () => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      practitioner: null,
      accessToken: null,
      isAuthenticated: false,
      setAuth: (practitioner, token) => set({ practitioner, accessToken: token, isAuthenticated: true }),
      clearAuth: () => set({ practitioner: null, accessToken: null, isAuthenticated: false }),
    }),
    { name: 'auth-storage' }
  )
);