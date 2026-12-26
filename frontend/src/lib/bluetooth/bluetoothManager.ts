"use client";

import { rhmApi } from '@/lib/api/rhm';
import {
  useBluetoothStore,
  type DiscoveredCharacteristic,
  type SupportedVitalType,
} from '@/stores/bluetoothStore';

// Standard Bluetooth SIG Health & Sensor Services (16-bit & 128-bit UUIDs)
export const BLE_SERVICES = {
  HEART_RATE: '0000180d-0000-1000-8000-00805f9b34fb',
  PULSE_OXIMETER: '00001822-0000-1000-8000-00805f9b34fb',
  BLOOD_PRESSURE: '00001810-0000-1000-8000-00805f9b34fb',
  HEALTH_THERMOMETER: '00001809-0000-1000-8000-00805f9b34fb',
  GLUCOSE: '00001808-0000-1000-8000-00805f9b34fb',
  RUNNING_SPEED_CADENCE: '00001814-0000-1000-8000-00805f9b34fb',
  CYCLING_SPEED_CADENCE: '00001816-0000-1000-8000-00805f9b34fb',
  WEIGHT_SCALE: '0000181d-0000-1000-8000-00805f9b34fb',
  BODY_COMPOSITION: '0000181b-0000-1000-8000-00805f9b34fb',
  BATTERY: '0000180f-0000-1000-8000-00805f9b34fb',
  DEVICE_INFO: '0000180a-0000-1000-8000-00805f9b34fb',
  GENERIC_ACCESS: '00001800-0000-1000-8000-00805f9b34fb',
} as const;

const ALL_OPTIONAL_SERVICES = Object.values(BLE_SERVICES);

const CHAR_UUIDS = {
  HEART_RATE_MEASUREMENT: '00002a37-0000-1000-8000-00805f9b34fb',
  PLX_SPOT_CHECK: '00002a5e-0000-1000-8000-00805f9b34fb',
  PLX_CONTINUOUS: '00002a5f-0000-1000-8000-00805f9b34fb',
  BP_MEASUREMENT: '00002a35-0000-1000-8000-00805f9b34fb',
  TEMP_MEASUREMENT: '00002a1c-0000-1000-8000-00805f9b34fb',
  GLUCOSE_MEASUREMENT: '00002a18-0000-1000-8000-00805f9b34fb',
  RSC_MEASUREMENT: '00002a53-0000-1000-8000-00805f9b34fb',
  BATTERY_LEVEL: '00002a19-0000-1000-8000-00805f9b34fb',
};

function parseSfloat(raw: number): number {
  let mantissa = raw & 0x0fff;
  if (mantissa >= 0x0800) mantissa -= 0x1000;
  let exponent = (raw >> 12) & 0x0f;
  if (exponent >= 0x08) exponent -= 0x10;
  return Number((mantissa * Math.pow(10, exponent)).toFixed(2));
}

function parseIeeeFloat(bytes: DataView, offset: number): number {
  const val = bytes.getUint32(offset, true);
  let mantissa = val & 0x00ffffff;
  if (mantissa >= 0x800000) mantissa -= 0x1000000;
  let exponent = bytes.getInt8(offset + 3);
  return Number((mantissa * Math.pow(10, exponent)).toFixed(2));
}

function toHex(dv: DataView): string {
  const arr: string[] = [];
  for (let i = 0; i < dv.byteLength; i++) {
    arr.push(dv.getUint8(i).toString(16).padStart(2, '0'));
  }
  return arr.join(' ');
}

class PersistentBluetoothManager {
  private activeDevice: any = null;
  private boundCharObjects: Map<string, any> = new Map();
  private lastPostByVital: Record<string, number> = {};

  isSupported(): boolean {
    return typeof navigator !== 'undefined' && Boolean((navigator as any).bluetooth);
  }

  private async postVital(
    vitalType: SupportedVitalType,
    value: number,
    unit: string,
    sourceName: string,
    gattUuid: string
  ) {
    if (!Number.isFinite(value)) return;

    useBluetoothStore.getState().updateMetric({
      vitalType,
      value,
      unit,
      timestamp: new Date().toISOString(),
    });

    // Throttle backend ingestion to once per 4s per vital type to avoid flooding SQLite
    const now = Date.now();
    if (this.lastPostByVital[vitalType] && now - this.lastPostByVital[vitalType] < 4000) {
      return;
    }
    this.lastPostByVital[vitalType] = now;

    const backendDeviceId = useBluetoothStore.getState().backendDeviceId;
    try {
      await rhmApi.ingestReading({
        device_id: backendDeviceId || undefined,
        source: sourceName,
        vital_type: vitalType,
        value,
        unit,
        measurement_quality: 'VALID',
        source_metadata: { context: 'RESTING', gatt_characteristic: gattUuid },
        measured_at: new Date().toISOString(),
      });
    } catch {
      // Non-blocking during stream
    }
  }

  private handleKnownCharacteristic(uuid: string, dv: DataView, sourceName: string): boolean {
    const low = uuid.toLowerCase();
    if (low === CHAR_UUIDS.HEART_RATE_MEASUREMENT && dv.byteLength >= 2) {
      const flags = dv.getUint8(0);
      const hr = flags & 0x01 && dv.byteLength >= 3 ? dv.getUint16(1, true) : dv.getUint8(1);
      void this.postVital('HEART_RATE', hr, 'bpm', sourceName, low);
      return true;
    }
    if ((low === CHAR_UUIDS.PLX_SPOT_CHECK || low === CHAR_UUIDS.PLX_CONTINUOUS) && dv.byteLength >= 3) {
      const spo2 = parseSfloat(dv.getUint16(1, true));
      if (spo2 >= 40 && spo2 <= 100) {
        void this.postVital('SPO2', spo2, '%', sourceName, low);
      }
      if (dv.byteLength >= 5) {
        const pulse = parseSfloat(dv.getUint16(3, true));
        if (pulse >= 25 && pulse <= 260) {
          void this.postVital('HEART_RATE', pulse, 'bpm', sourceName, low);
        }
      }
      return true;
    }
    if (low === CHAR_UUIDS.BP_MEASUREMENT && dv.byteLength >= 7) {
      const sys = parseSfloat(dv.getUint16(1, true));
      const dia = parseSfloat(dv.getUint16(3, true));
      if (sys > 40 && sys < 300) void this.postVital('BP_SYSTOLIC', sys, 'mmhg', sourceName, low);
      if (dia > 20 && dia < 200) void this.postVital('BP_DIASTOLIC', dia, 'mmhg', sourceName, low);
      return true;
    }
    if (low === CHAR_UUIDS.TEMP_MEASUREMENT && dv.byteLength >= 5) {
      const tempC = parseIeeeFloat(dv, 1);
      if (tempC >= 25 && tempC <= 45) {
        void this.postVital('TEMPERATURE', tempC, 'celsius', sourceName, low);
      }
      return true;
    }
    if (low === CHAR_UUIDS.GLUCOSE_MEASUREMENT && dv.byteLength >= 14) {
      const rawConc = parseSfloat(dv.getUint16(12, true));
      const mgDl = rawConc < 1 ? Math.round(rawConc * 100000) : rawConc;
      if (mgDl >= 20 && mgDl <= 600) {
        void this.postVital('BLOOD_GLUCOSE', mgDl, 'mg/dl', sourceName, low);
      }
      return true;
    }
    if (low === CHAR_UUIDS.RSC_MEASUREMENT && dv.byteLength >= 4) {
      // Bluetooth SIG 0x2A53: Byte 0 = flags, Bytes 1-2 = uint16 speed, Byte 3 = uint8 cadence (spm)
      const cadenceSpm = dv.getUint8(3);
      void this.postVital('STEPS', cadenceSpm, 'steps', sourceName, low);
      return true;
    }
    if (low === CHAR_UUIDS.BATTERY_LEVEL && dv.byteLength >= 1) {
      useBluetoothStore.getState().setStateValues({ batteryLevel: dv.getUint8(0) });
      return true;
    }
    return false;
  }

  private onCharacteristicChanged(charUuid: string, dv: DataView, sourceName: string) {
    const hex = toHex(dv);
    const numGuess = dv.byteLength >= 2 ? dv.getUint16(0, true) : dv.byteLength === 1 ? dv.getUint8(0) : null;
    useBluetoothStore.getState().updateCharacteristicReading(charUuid, hex, numGuess);

    if (this.handleKnownCharacteristic(charUuid, dv, sourceName)) {
      return;
    }

    // Check if the user manually mapped this custom characteristic to a vital type
    const charMeta = useBluetoothStore
      .getState()
      .characteristics.find((c) => c.characteristicUuid === charUuid);
    if (charMeta?.mappedVital && dv.byteLength >= 1) {
      const val = dv.byteLength >= 2 ? dv.getUint8(1) || dv.getUint8(0) : dv.getUint8(0);
      void this.postVital(
        charMeta.mappedVital,
        val,
        charMeta.mappedUnit || 'unit',
        sourceName,
        charUuid
      );
    }
  }

  async connect(mode: 'standard' | 'universal'): Promise<{ id: string; name: string; servicesCount: number }> {
    const bluetooth = (navigator as any)?.bluetooth;
    if (!bluetooth) {
      throw new Error('Web Bluetooth requires Chrome, Edge, or Android Chrome over HTTPS or localhost.');
    }

    const store = useBluetoothStore.getState();
    store.setStateValues({ isScanning: true, status: 'connecting', error: null });

    try {
      const requestOpts: any =
        mode === 'universal'
          ? {
              acceptAllDevices: true,
              optionalServices: ALL_OPTIONAL_SERVICES,
            }
          : {
              filters: [
                { services: [BLE_SERVICES.HEART_RATE] },
                { services: [BLE_SERVICES.PULSE_OXIMETER] },
                { services: [BLE_SERVICES.BLOOD_PRESSURE] },
                { services: [BLE_SERVICES.HEALTH_THERMOMETER] },
                { services: [BLE_SERVICES.GLUCOSE] },
                { services: [BLE_SERVICES.RUNNING_SPEED_CADENCE] },
                { services: [BLE_SERVICES.WEIGHT_SCALE] },
              ],
              optionalServices: ALL_OPTIONAL_SERVICES,
            };

      const selected = await bluetooth.requestDevice(requestOpts);
      if (!selected.gatt) {
        throw new Error('Selected device does not expose a GATT server.');
      }

      this.activeDevice = selected;
      const sourceName = selected.name || `Bluetooth Device (${selected.id.slice(0, 6)})`;

      selected.addEventListener('gattserverdisconnected', () => {
        useBluetoothStore.getState().setStateValues({ status: 'reconnecting' });
        setTimeout(() => {
          void this.reconnectActive();
        }, 2500);
      });

      const server = await selected.gatt.connect();
      const services = await server.getPrimaryServices();

      const discovered: DiscoveredCharacteristic[] = [];
      this.boundCharObjects.clear();

      for (const service of services) {
        try {
          const chars = await service.getCharacteristics();
          for (const ch of chars) {
            const props: string[] = [];
            if (ch.properties.read) props.push('read');
            if (ch.properties.notify) props.push('notify');
            if (ch.properties.indicate) props.push('indicate');
            if (ch.properties.write) props.push('write');

            const item: DiscoveredCharacteristic = {
              serviceUuid: service.uuid,
              characteristicUuid: ch.uuid,
              properties: props,
            };
            discovered.push(item);
            this.boundCharObjects.set(ch.uuid, ch);

            if (ch.properties.notify || ch.properties.indicate) {
              try {
                await ch.startNotifications();
                ch.addEventListener('characteristicvaluechanged', (ev: any) => {
                  const dv: DataView | undefined = ev?.target?.value;
                  if (dv) this.onCharacteristicChanged(ch.uuid, dv, sourceName);
                });
              } catch {
                // Skip characteristics requiring OS-level bonding if not yet bonded
              }
            } else if (ch.properties.read && ch.uuid.toLowerCase() === CHAR_UUIDS.BATTERY_LEVEL) {
              try {
                const dv = await ch.readValue();
                this.handleKnownCharacteristic(ch.uuid, dv, sourceName);
              } catch {
                // ignore
              }
            }
          }
        } catch {
          // Some services reject enumeration cleanly
        }
      }

      // Register or sync device in backend
      let backendId: string | null = null;
      try {
        const reg = await rhmApi.addDevice({
          device_name: sourceName,
          device_type: 'SMARTWATCH',
          device_category: 'WEARABLE',
          integration_type: 'BLUETOOTH_BLE',
          manufacturer: 'Bluetooth Device',
          model: selected.id,
        });
        backendId = reg?.id || null;
      } catch {
        // Non-fatal
      }

      useBluetoothStore.getState().setStateValues({
        connectedDeviceId: selected.id,
        backendDeviceId: backendId,
        deviceName: sourceName,
        isScanning: false,
        status: 'connected',
        error: null,
        characteristics: discovered,
      });

      return { id: selected.id, name: sourceName, servicesCount: services.length };
    } catch (err: any) {
      let msg = err?.message || 'Unable to pair Bluetooth device.';
      if (err?.name === 'NotFoundError') msg = 'No device selected in browser prompt.';
      if (err?.name === 'NotAllowedError') msg = 'Bluetooth permission denied.';
      useBluetoothStore.getState().setStateValues({
        isScanning: false,
        status: 'error',
        error: msg,
      });
      throw new Error(msg);
    }
  }

  async readCharacteristicOnce(charUuid: string) {
    const ch = this.boundCharObjects.get(charUuid);
    const name = useBluetoothStore.getState().deviceName || 'Bluetooth Device';
    if (!ch) return;
    const dv = await ch.readValue();
    this.onCharacteristicChanged(charUuid, dv, name);
  }

  async reconnectActive() {
    if (!this.activeDevice?.gatt) return;
    try {
      await this.activeDevice.gatt.connect();
      useBluetoothStore.getState().setStateValues({ status: 'connected' });
    } catch {
      useBluetoothStore.getState().setStateValues({ status: 'error' });
    }
  }

  disconnect() {
    if (this.activeDevice?.gatt?.connected) {
      this.activeDevice.gatt.disconnect();
    }
    this.activeDevice = null;
    this.boundCharObjects.clear();
    useBluetoothStore.getState().reset();
  }
}

export const bluetoothManager = new PersistentBluetoothManager();
