import { useUIStore } from '@/stores/uiStore';

export const useModal = () => {
  const { isModalOpen, modalContent, openModal, closeModal } = useUIStore();
  return { isModalOpen, modalContent, openModal, closeModal };
};