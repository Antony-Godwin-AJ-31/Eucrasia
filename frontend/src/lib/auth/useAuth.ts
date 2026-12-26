import { useAuthStore } from '@/stores/authStore';

export const useAuth = () => {
  const { practitioner, isAuthenticated, setAuth, clearAuth } = useAuthStore();
  return { practitioner, isAuthenticated, setAuth, clearAuth };
};