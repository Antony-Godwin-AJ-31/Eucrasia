import { create } from 'zustand';
import { initSession as apiInitSession } from '@/lib/api/session';

interface SessionState {
  sessionId: string | null;
  locale: string;
  isInitialized: boolean;
  initSession: () => Promise<void>;
  clearSession: () => void;
  setLocale: (locale: string) => void;
}

export const useSessionStore = create<SessionState>((set) => ({
  sessionId: null,
  locale: 'en',
  isInitialized: false,
  initSession: async () => {
    try {
      const id = await apiInitSession();
      set({ sessionId: id, isInitialized: true });
    } catch (error) {
      console.error('Failed to init session', error);
      throw error;
    }
  },
  clearSession: () => set({ sessionId: null, isInitialized: false }),
  setLocale: (locale) => set({ locale }),
}));