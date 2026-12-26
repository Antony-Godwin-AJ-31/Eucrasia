import { useToastStore } from '@/stores/toastStore';

export const useToast = () => {
  const { addToast, removeToast } = useToastStore();
  return { toast: addToast, dismiss: removeToast };
};