import { useUIStore } from '@/stores/uiStore';

export const useDrawer = () => {
  const { isDrawerOpen, drawerContent, openDrawer, closeDrawer } = useUIStore();
  return { isDrawerOpen, drawerContent, openDrawer, closeDrawer };
};