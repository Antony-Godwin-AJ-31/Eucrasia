"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Bluetooth, BluetoothConnected, HeartPulse, Loader2 } from "lucide-react";
import * as rhmApi from "@/lib/api/rhm";
import { useRHMStore } from "@/stores/rhmStore";

type BLECharacteristic = {
  value?: DataView;
  startNotifications: () => Promise<BLECharacteristic>;
  stopNotifications: () => Promise<BLECharacteristic>;
  addEventListener: (type: string, listener: (event: { target?: { value?: DataView } }) => void) => void;
};
type BLEServer = {
  connected: boolean;
  getPrimaryService: (service: string) => Promise<{ getCharacteristic: (characteristic: string) => Promise<BLECharacteristic> }>;
  disconnect: () => void;
};
type BLEDevice = {
  id: string;
  name?: string;
  gatt?: { connect: () => Promise<BLEServer> };
  addEventListener: (type: string, listener: () => void) => void;
};
type BluetoothNavigator = Navigator & {
  bluetooth?: { requestDevice: (options: object) => Promise<BLEDevice> };
};

const HEART_RATE_SERVICE = "0000180d-0000-1000-8000-00805f9b34fb";
const HEART_RATE_MEASUREMENT = "00002a37-0000-1000-8000-00805f9b34fb";
const PULSE_OXIMETER_SERVICE = "00001822-0000-1000-8000-00805f9b34fb";
const PLX_CONTINUOUS_MEASUREMENT = "00002a5f-0000-1000-8000-00805f9b34fb";
const serviceIds = [HEART_RATE_SERVICE, PULSE_OXIMETER_SERVICE];

function sfloat(data: DataView, offset: number): number {
  const raw = data.getUint16(offset, true);
  let mantissa = raw & 0x0fff;
  if (mantissa >= 0x0800) mantissa -= 0x1000;
  let exponent = (raw >> 12) & 0x0f;
  if (exponent >= 0x08) exponent -= 0x10;
  return mantissa * Math.pow(10, exponent);
}

export function DeviceSimulator() {
  const [deviceName, setDeviceName] = useState<string | null>(null);
  const [heartRate, setHeartRate] = useState<number | null>(null);
  const [spo2, setSpo2] = useState<number | null>(null);
  const [context, setContext] = useState<"RESTING" | "EXERCISE" | "UNKNOWN">("UNKNOWN");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const contextRef = useRef<"RESTING" | "EXERCISE" | "UNKNOWN">("UNKNOWN");
  const serverRef = useRef<BLEServer | null>(null);
  const recordIdRef = useRef<string | null>(null);
  const disconnectRef = useRef<(() => void) | null>(null);
  const fetchDashboard = useRHMStore(state => state.fetchDashboard);

  useEffect(() => () => disconnectRef.current?.(), []);

  const persist = useCallback(async (readings: Array<{ vital_type: "HEART_RATE" | "SPO2"; value: number; unit: string }>, source: string) => {
    await rhmApi.ingestBatch(readings.map(reading => ({
      ...reading,
      source,
      device_id: recordIdRef.current || undefined,
      measurement_quality: "VALID",
      measured_at: new Date().toISOString(),
      source_metadata: { transport: "bluetooth_le", context: contextRef.current },
    })));
    await fetchDashboard();
  }, [fetchDashboard]);

  const connect = async () => {
    setError("");
    const bluetooth = (navigator as BluetoothNavigator).bluetooth;
    if (!bluetooth) {
      setError("Bluetooth is unavailable in this browser. Use a supported Chromium browser over HTTPS, or connect through a phone health platform.");
      return;
    }
    setBusy(true);
    try {
      const device = await bluetooth.requestDevice({
        filters: [{ services: [HEART_RATE_SERVICE] }, { services: [PULSE_OXIMETER_SERVICE] }],
        optionalServices: serviceIds,
      });
      if (!device.gatt) throw new Error("unsupported");
      const server = await device.gatt.connect();
      serverRef.current = server;
      const name = device.name || "Bluetooth wearable";
      const savedDevices = await rhmApi.listDevices();
      const savedDevice = savedDevices.find((item: any) => item.device_name === name);
      const deviceRecord = savedDevice || await useRHMStore.getState().addDevice({
          device_name: name,
          device_type: "SMARTWATCH",
          device_category: "WEARABLE",
          integration_type: "BLUETOOTH_BLE",
        });
      recordIdRef.current = deviceRecord.id;
      await rhmApi.updateDeviceStatus(deviceRecord.id, { connection_state: "CONNECTED", last_sync_at: new Date().toISOString() });

      const subscriptions: Array<() => void> = [];
      let activeServices = 0;
      try {
        const service = await server.getPrimaryService(HEART_RATE_SERVICE);
        const characteristic = await service.getCharacteristic(HEART_RATE_MEASUREMENT);
        const onHeartRate = (event: { target?: { value?: DataView } }) => {
          const data = event.target?.value || characteristic.value;
          if (!data || data.byteLength < 2) return;
          const bpm = data.getUint8(0) & 1 ? data.getUint16(1, true) : data.getUint8(1);
          setHeartRate(bpm);
          void persist([{ vital_type: "HEART_RATE", value: bpm, unit: "bpm" }], device.name || "Bluetooth wearable").catch(() => setError("Connected, but could not sync a heart-rate reading."));
        };
        characteristic.addEventListener("characteristicvaluechanged", onHeartRate);
        await characteristic.startNotifications();
        activeServices += 1;
        subscriptions.push(() => { void characteristic.stopNotifications(); });
      } catch {
        // A pulse-oximeter-only wearable can still provide a live stream.
      }

      try {
        const service = await server.getPrimaryService(PULSE_OXIMETER_SERVICE);
        const characteristic = await service.getCharacteristic(PLX_CONTINUOUS_MEASUREMENT);
        const onSpo2 = (event: { target?: { value?: DataView } }) => {
          const data = event.target?.value || characteristic.value;
          if (!data || data.byteLength < 3) return;
          const value = sfloat(data, 1);
          if (value >= 0 && value <= 100) {
            setSpo2(value);
            void persist([{ vital_type: "SPO2", value, unit: "%" }], device.name || "Bluetooth wearable").catch(() => setError("Connected, but could not sync an oxygen reading."));
          }
        };
        characteristic.addEventListener("characteristicvaluechanged", onSpo2);
        await characteristic.startNotifications();
        activeServices += 1;
        subscriptions.push(() => { void characteristic.stopNotifications(); });
      } catch {
        // Heart-rate-only wearables are common; SpO2 is optional.
      }

      device.addEventListener("gattserverdisconnected", () => {
        if (recordIdRef.current) void rhmApi.updateDeviceStatus(recordIdRef.current, { connection_state: "DISCONNECTED" });
        recordIdRef.current = null;
        setDeviceName(null);
        setHeartRate(null);
        setSpo2(null);
        serverRef.current = null;
      });
      disconnectRef.current = () => {
        const savedDeviceId = recordIdRef.current;
        subscriptions.forEach(stop => stop());
        server.disconnect();
        recordIdRef.current = null;
        if (savedDeviceId) void rhmApi.updateDeviceStatus(savedDeviceId, { connection_state: "DISCONNECTED" }).catch(() => undefined);
      };
      if (!activeServices) {
        disconnectRef.current();
        disconnectRef.current = null;
        setError("This wearable paired, but it does not provide live heart-rate or oxygen readings supported by this connection.");
        return;
      }
      setDeviceName(name);
    } catch (cause: any) {
      serverRef.current?.disconnect();
      serverRef.current = null;
      recordIdRef.current = null;
      if (cause?.name === "NotFoundError") setError("No compatible health wearable was selected.");
      else if (cause?.name === "NotAllowedError") setError("Connection was cancelled. Choose a nearby wearable to continue.");
      else if (cause?.message === "unsupported") setError("This wearable does not offer a supported live health service.");
      else setError("We could not connect to that wearable. Make sure it is nearby, charged, and not connected to another app, then try again.");
    } finally {
      setBusy(false);
    }
  };

  const disconnect = () => {
    disconnectRef.current?.();
    disconnectRef.current = null;
    setDeviceName(null);
    setHeartRate(null);
    setSpo2(null);
    recordIdRef.current = null;
  };

  return (
    <section className="bg-slate-900 rounded-xl p-6 text-white border border-slate-700 mb-8 shadow-xl">
      <div className="flex flex-wrap items-center justify-between gap-4 mb-5">
        <div className="flex items-center gap-3">
          {deviceName ? <BluetoothConnected className="w-6 h-6 text-emerald-400" /> : <Bluetooth className="w-6 h-6 text-slate-400" />}
          <div><h2 className="text-xl font-bold">Wearable connection</h2><p className="text-sm text-slate-400">Nearby Bluetooth health sensor</p></div>
        </div>
        <button onClick={deviceName ? disconnect : connect} disabled={busy} className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 disabled:opacity-60 flex items-center gap-2">
          {busy && <Loader2 className="w-4 h-4 animate-spin" />}{deviceName ? "Disconnect" : "Connect wearable"}
        </button>
      </div>
      {deviceName && <div className="mb-4 text-sm text-emerald-300">Connected to {deviceName}. Live readings sync while this page remains open.</div>}
      {deviceName && <label className="mb-4 flex items-center gap-3 text-sm text-slate-300">Current activity context
        <select value={context} onChange={event => { const next = event.target.value as typeof context; contextRef.current = next; setContext(next); }} className="rounded bg-slate-800 border border-slate-600 px-3 py-2 text-white">
          <option value="UNKNOWN">Unknown</option><option value="RESTING">At rest</option><option value="EXERCISE">Exercising</option>
        </select>
      </label>}
      <div className="grid grid-cols-2 gap-4">
        <div className="bg-slate-800 p-4 rounded-lg border border-slate-700"><div className="flex gap-2 text-slate-400 text-sm"><HeartPulse className="w-4 h-4" />Heart rate</div><div className="mt-2 text-2xl font-bold">{heartRate == null ? "--" : `${heartRate} bpm`}</div></div>
        <div className="bg-slate-800 p-4 rounded-lg border border-slate-700"><div className="text-slate-400 text-sm">Blood oxygen</div><div className="mt-2 text-2xl font-bold">{spo2 == null ? "--" : `${spo2}%`}</div></div>
      </div>
      {error && <p role="status" className="mt-4 text-sm text-amber-300">{error}</p>}
      {!deviceName && !error && <p className="mt-4 text-sm text-slate-400">Choose a wearable that shares heart-rate or oxygen readings over Bluetooth. Keep this page open during monitoring; locked-screen or background tracking needs a compatible phone app.</p>}
    </section>
  );
}
