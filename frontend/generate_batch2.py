import os
import json

base_dir = r"d:\Eucrasia\frontend"

files = {
    "src/stores/authStore.ts": """import { create } from 'zustand';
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
);""",
    "src/stores/sessionStore.ts": """import { create } from 'zustand';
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
}));""",
    "src/stores/toastStore.ts": """import { create } from 'zustand';

export type ToastVariant = 'success' | 'error' | 'info' | 'warning';

export interface Toast {
  id: string;
  message: string;
  variant: ToastVariant;
}

interface ToastState {
  toasts: Toast[];
  addToast: (toast: Omit<Toast, 'id'>) => void;
  removeToast: (id: string) => void;
  clearToasts: () => void;
}

export const useToastStore = create<ToastState>((set) => ({
  toasts: [],
  addToast: (toast) =>
    set((state) => ({
      toasts: [...state.toasts, { ...toast, id: Math.random().toString(36).substring(2, 9) }],
    })),
  removeToast: (id) =>
    set((state) => ({ toasts: state.toasts.filter((t) => t.id !== id) })),
  clearToasts: () => set({ toasts: [] }),
}));""",
    "src/stores/uiStore.ts": """import { create } from 'zustand';
import React from 'react';

interface UIState {
  isModalOpen: boolean;
  modalContent: React.ReactNode | null;
  isDrawerOpen: boolean;
  drawerContent: React.ReactNode | null;
  openModal: (content: React.ReactNode) => void;
  closeModal: () => void;
  openDrawer: (content: React.ReactNode) => void;
  closeDrawer: () => void;
}

export const useUIStore = create<UIState>((set) => ({
  isModalOpen: false,
  modalContent: null,
  isDrawerOpen: false,
  drawerContent: null,
  openModal: (content) => set({ isModalOpen: true, modalContent: content }),
  closeModal: () => set({ isModalOpen: false, modalContent: null }),
  openDrawer: (content) => set({ isDrawerOpen: true, drawerContent: content }),
  closeDrawer: () => set({ isDrawerOpen: false, drawerContent: null }),
}));""",
    "src/lib/api/client.ts": """import axios from 'axios';
import { useAuthStore } from '@/stores/authStore';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export const apiClient = axios.create({
  baseURL: `${API_BASE}/api/v1`,
  withCredentials: true,
  headers: { 'Content-Type': 'application/json' },
});

apiClient.interceptors.request.use((config) => {
  const token = useAuthStore.getState().accessToken;
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      useAuthStore.getState().clearAuth();
    }
    return Promise.reject(error);
  }
);""",
    "src/lib/api/health.ts": """import { apiClient } from './client';

export const checkHealth = async () => {
  const { data } = await apiClient.get('/health');
  return data;
};""",
    "src/lib/api/auth.ts": """import { apiClient } from './client';

export const login = async (email: string, password: string) => {
  const { data } = await apiClient.post('/auth/login', { email, password });
  return data;
};""",
    "src/lib/api/session.ts": """import { apiClient } from './client';

export const initSession = async (): Promise<string> => {
  // In a real app, this would hit /api/v1/session/init
  // Mocking the response for this phase
  return new Promise((resolve) => {
    setTimeout(() => {
      resolve('session_' + Math.random().toString(36).substring(7));
    }, 1000);
  });
};""",
    "src/lib/api/types.ts": """export interface ApiResponse<T> {
  data: T;
  message: string;
}""",
    "src/lib/auth/useAuth.ts": """import { useAuthStore } from '@/stores/authStore';

export const useAuth = () => {
  const { practitioner, isAuthenticated, setAuth, clearAuth } = useAuthStore();
  return { practitioner, isAuthenticated, setAuth, clearAuth };
};""",
    "src/lib/auth/withAuth.tsx": """import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from './useAuth';

export const withAuth = (WrappedComponent: React.ComponentType) => {
  return function ProtectedRoute(props: any) {
    const { isAuthenticated } = useAuth();
    const router = useRouter();

    useEffect(() => {
      if (!isAuthenticated) {
        router.push('/practitioner/login');
      }
    }, [isAuthenticated, router]);

    if (!isAuthenticated) {
      return null;
    }

    return <WrappedComponent {...props} />;
  };
};""",
    "src/lib/hooks/useToast.ts": """import { useToastStore } from '@/stores/toastStore';

export const useToast = () => {
  const { addToast, removeToast } = useToastStore();
  return { toast: addToast, dismiss: removeToast };
};""",
    "src/lib/hooks/useModal.ts": """import { useUIStore } from '@/stores/uiStore';

export const useModal = () => {
  const { isModalOpen, modalContent, openModal, closeModal } = useUIStore();
  return { isModalOpen, modalContent, openModal, closeModal };
};""",
    "src/lib/hooks/useDrawer.ts": """import { useUIStore } from '@/stores/uiStore';

export const useDrawer = () => {
  const { isDrawerOpen, drawerContent, openDrawer, closeDrawer } = useUIStore();
  return { isDrawerOpen, drawerContent, openDrawer, closeDrawer };
};""",
    "src/lib/hooks/useMediaQuery.ts": """import { useState, useEffect } from 'react';

export const useMediaQuery = (query: string) => {
  const [matches, setMatches] = useState(false);

  useEffect(() => {
    const media = window.matchMedia(query);
    if (media.matches !== matches) {
      setMatches(media.matches);
    }
    const listener = () => setMatches(media.matches);
    window.addEventListener('resize', listener);
    return () => window.removeEventListener('resize', listener);
  }, [matches, query]);

  return matches;
};""",
    "tests/setup.ts": """import '@testing-library/jest-dom';
import { vi } from 'vitest';

vi.mock('next-intl', () => ({
  useTranslations: () => (key: string) => key,
}));

vi.mock('framer-motion', async () => {
  const actual = await vi.importActual('framer-motion');
  return {
    ...actual,
    useReducedMotion: () => true,
  };
});

vi.mock('next/navigation', () => ({
  useRouter: () => ({ push: vi.fn() }),
  usePathname: () => '/',
}));""",
    "tests/components/Button.test.tsx": """import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, it, expect, vi } from 'vitest';
import { Button } from '@/components/ui/Button';

describe('Button', () => {
  it('renders primary button', () => {
    render(<Button variant="primary">Click Me</Button>);
    expect(screen.getByText('Click Me')).toBeInTheDocument();
  });

  it('renders loading state', () => {
    render(<Button isLoading>Click Me</Button>);
    expect(screen.getByRole('button')).toBeDisabled();
  });

  it('calls onClick handler', async () => {
    const onClick = vi.fn();
    render(<Button onClick={onClick}>Click Me</Button>);
    await userEvent.click(screen.getByText('Click Me'));
    expect(onClick).toHaveBeenCalledTimes(1);
  });

  it('is keyboard accessible', async () => {
    const onClick = vi.fn();
    render(<Button onClick={onClick}>Click Me</Button>);
    const button = screen.getByText('Click Me');
    button.focus();
    await userEvent.keyboard('{Enter}');
    expect(onClick).toHaveBeenCalledTimes(1);
  });
});""",
    "tests/components/AppShell.test.tsx": """import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { AppShell } from '@/components/shell/AppShell';

describe('AppShell', () => {
  it('renders children content', () => {
    render(<AppShell><div data-testid="child">Test Content</div></AppShell>);
    expect(screen.getByTestId('child')).toBeInTheDocument();
  });

  it('skip link is present', () => {
    render(<AppShell>Test Content</AppShell>);
    expect(screen.getByText('a11y.skip_to_main')).toBeInTheDocument();
  });
});""",
    "tests/pages/home.test.tsx": """import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import HomePage from '@/app/[locale]/page';

describe('HomePage', () => {
  it('renders without crashing', () => {
    render(<HomePage />);
    expect(screen.getByText('hero.headline')).toBeInTheDocument();
  });
});"""
}

for rel_path, content in files.items():
    abs_path = os.path.join(base_dir, rel_path)
    os.makedirs(os.path.dirname(abs_path), exist_ok=True)
    with open(abs_path, 'w', encoding='utf-8') as f:
        f.write(content)

print("Batch 2 created.")
