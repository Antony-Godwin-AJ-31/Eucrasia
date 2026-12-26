import { create } from 'zustand';

interface LocationState {
  lat: number | null;
  lng: number | null;
  accuracy: number | null;
  label: string;
  source: 'gps' | 'search' | 'caregiver' | 'unset';
  gpsError: string | null;
  updatedAt: number | null;
  setLocation: (
    lat: number,
    lng: number,
    options?: { accuracy?: number | null; label?: string; source?: 'gps' | 'search' | 'caregiver' }
  ) => void;
  setGpsError: (err: string | null) => void;
}

export const useLocationStore = create<LocationState>((set) => ({
  lat: null,
  lng: null,
  accuracy: null,
  label: '',
  source: 'unset',
  gpsError: null,
  updatedAt: null,
  setLocation: (lat, lng, options) =>
    set({
      lat,
      lng,
      accuracy: options?.accuracy ?? null,
      label: options?.label ?? `${lat.toFixed(4)}, ${lng.toFixed(4)}`,
      source: options?.source ?? 'gps',
      gpsError: null,
      updatedAt: Date.now(),
    }),
  setGpsError: (gpsError) => set({ gpsError }),
}));
