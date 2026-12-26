'use client';

import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export interface CartMedicineItem {
  medicine_id: string;
  brand_name: string;
  generic_name: string;
  strength: string;
  dosage_form: string;
  pack_size?: string | null;
  mrp_inr?: number | null;
  quantity: number;
  schedule_category: string;
  requires_prescription: boolean;
}

interface CartState {
  items: CartMedicineItem[];
  selectedPharmacy: {
    id: string;
    name: string;
    address: string;
    phone?: string | null;
    lat?: number;
    lng?: number;
  } | null;
  addItem: (item: Omit<CartMedicineItem, 'quantity'>, qty?: number) => void;
  removeItem: (medicineId: string) => void;
  updateQuantity: (medicineId: string, quantity: number) => void;
  setSelectedPharmacy: (pharmacy: CartState['selectedPharmacy']) => void;
  clearCart: () => void;
}

export const useCartStore = create<CartState>()(
  persist(
    (set) => ({
      items: [],
      selectedPharmacy: null,
      addItem: (item, qty = 1) =>
        set((state) => {
          const existing = state.items.find((i) => i.medicine_id === item.medicine_id);
          if (existing) {
            return {
              items: state.items.map((i) =>
                i.medicine_id === item.medicine_id
                  ? { ...i, quantity: Math.min(20, i.quantity + qty) }
                  : i
              ),
            };
          }
          return {
            items: [...state.items, { ...item, quantity: Math.max(1, qty) }],
          };
        }),
      removeItem: (medicineId) =>
        set((state) => ({
          items: state.items.filter((i) => i.medicine_id !== medicineId),
        })),
      updateQuantity: (medicineId, quantity) =>
        set((state) => {
          if (quantity <= 0) {
            return { items: state.items.filter((i) => i.medicine_id !== medicineId) };
          }
          return {
            items: state.items.map((i) =>
              i.medicine_id === medicineId ? { ...i, quantity: Math.min(20, quantity) } : i
            ),
          };
        }),
      setSelectedPharmacy: (pharmacy) => set({ selectedPharmacy: pharmacy }),
      clearCart: () => set({ items: [] }),
    }),
    { name: 'eucrasia-otc-cart' }
  )
);
