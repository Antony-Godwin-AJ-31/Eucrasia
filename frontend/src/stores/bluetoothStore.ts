import { create } from 'zustand';

export type SupportedVitalType =
  | 'HEART_RATE'
  | 'SPO2'
  | 'BP_SYSTOLIC'
  | 'BP_DIASTOLIC'
  | 'TEMPERATURE'
  | 'BLOOD_GLUCOSE'
  | 'STEPS'
  | 'RESPIRATORY_RATE';

export interface DiscoveredCharacteristic {
  serviceUuid: string;
  characteristicUuid: string;
  properties: string[];
  lastHex?: string;
  lastNumeric?: number | null;
  mappedVital?: SupportedVitalType | '';
  mappedUnit?: string;
}

export interface LiveBLEMetric {
  vitalType: SupportedVitalType;
  value: number;
  unit: string;
  timestamp: string;
}

interface BluetoothState {
  connectedDeviceId: string | null;
  backendDeviceId: string | null;
  deviceName: string | null;
  batteryLevel: number | null;
  isScanning: boolean;
  status: 'idle' | 'connecting' | 'connected' | 'reconnecting' | 'error';
  error: string | null;
  characteristics: DiscoveredCharacteristic[];
  liveMetrics: Record<string, LiveBLEMetric>;
  setStateValues: (partial: Partial<BluetoothState>) => void;
  updateMetric: (metric: LiveBLEMetric) => void;
  updateCharacteristicReading: (charUuid: string, hex: string, num: number | null) => void;
  mapCharacteristic: (charUuid: string, vitalType: SupportedVitalType | '', unit: string) => void;
  reset: () => void;
}

export const useBluetoothStore = create<BluetoothState>((set) => ({
  connectedDeviceId: null,
  backendDeviceId: null,
  deviceName: null,
  batteryLevel: null,
  isScanning: false,
  status: 'idle',
  error: null,
  characteristics: [],
  liveMetrics: {},
  setStateValues: (partial) => set(partial),
  updateMetric: (metric) =>
    set((state) => ({
      liveMetrics: {
        ...state.liveMetrics,
        [metric.vitalType]: metric,
      },
    })),
  updateCharacteristicReading: (charUuid, hex, num) =>
    set((state) => ({
      characteristics: state.characteristics.map((c) =>
        c.characteristicUuid === charUuid ? { ...c, lastHex: hex, lastNumeric: num } : c
      ),
    })),
  mapCharacteristic: (charUuid, vitalType, unit) =>
    set((state) => ({
      characteristics: state.characteristics.map((c) =>
        c.characteristicUuid === charUuid ? { ...c, mappedVital: vitalType, mappedUnit: unit } : c
      ),
    })),
  reset: () =>
    set({
      connectedDeviceId: null,
      backendDeviceId: null,
      deviceName: null,
      batteryLevel: null,
      isScanning: false,
      status: 'idle',
      error: null,
      characteristics: [],
      liveMetrics: {},
    }),
}));
