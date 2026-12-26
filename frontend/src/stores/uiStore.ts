import { create } from 'zustand';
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
}));