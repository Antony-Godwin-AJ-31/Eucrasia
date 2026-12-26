"use client";

import React, { useState } from 'react';
import {
  Bluetooth,
  BluetoothConnected,
  Loader2,
  Heart,
  Activity,
  Thermometer,
  Footprints,
  Sliders,
  Unplug,
  RefreshCw,
} from 'lucide-react';
import { bluetoothManager } from '@/lib/bluetooth/bluetoothManager';
import { useBluetoothStore, type SupportedVitalType } from '@/stores/bluetoothStore';

const VITAL_MAPPINGS: { label: string; value: SupportedVitalType | ''; unit: string }[] = [
  { label: 'Unmapped', value: '', unit: '' },
  { label: 'Heart Rate (bpm)', value: 'HEART_RATE', unit: 'bpm' },
  { label: 'Blood Oxygen SpO2 (%)', value: 'SPO2', unit: '%' },
  { label: 'Systolic BP (mmHg)', value: 'BP_SYSTOLIC', unit: 'mmhg' },
  { label: 'Diastolic BP (mmHg)', value: 'BP_DIASTOLIC', unit: 'mmhg' },
  { label: 'Body Temperature (C)', value: 'TEMPERATURE', unit: 'celsius' },
  { label: 'Blood Glucose (mg/dL)', value: 'BLOOD_GLUCOSE', unit: 'mg/dl' },
  { label: 'Steps / Cadence', value: 'STEPS', unit: 'steps' },
];

export default function BluetoothScanner({
  onSelectDevice,
}: {
  onSelectDevice?: (device: { id: string; name: string }) => void;
}) {
  const {
    connectedDeviceId,
    deviceName,
    batteryLevel,
    isScanning,
    status,
    error,
    characteristics,
    liveMetrics,
    mapCharacteristic,
  } = useBluetoothStore();

  const [showInspector, setShowInspector] = useState(false);

  const handleScan = async (mode: 'standard' | 'universal') => {
    try {
      const dev = await bluetoothManager.connect(mode);
      if (onSelectDevice) {
        onSelectDevice({ id: dev.id, name: dev.name });
      }
    } catch {
      // Error state handled inside useBluetoothStore
    }
  };

  const supported = bluetoothManager.isSupported();
  const metricEntries = Object.values(liveMetrics);

  return (
    <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-start gap-3.5">
          <div
            className={`w-12 h-12 rounded-xl flex items-center justify-center shrink-0 border ${
              status === 'connected'
                ? 'bg-emerald-50 border-emerald-200 text-emerald-700'
                : 'bg-teal-50 border-teal-200 text-teal-700'
            }`}
          >
            {status === 'connected' ? (
              <BluetoothConnected className="w-6 h-6" />
            ) : (
              <Bluetooth className="w-6 h-6" />
            )}
          </div>
          <div>
            <h3 className="text-lg font-bold text-slate-900">
              {status === 'connected'
                ? `Connected: ${deviceName}`
                : 'Pair Any Bluetooth Monitoring Device'}
            </h3>
            <p className="text-xs text-slate-600 mt-1 max-w-xl">
              Use Standard Health Scan for certified medical sensors, or Universal Device Scan to inspect and stream from any Bluetooth wearable, phone, ring, or custom BLE monitor.
            </p>
          </div>
        </div>

        {status === 'connected' && (
          <div className="flex items-center gap-2 shrink-0">
            {batteryLevel !== null && (
              <span className="px-2.5 py-1 bg-slate-100 border border-slate-200 rounded-lg text-xs font-mono font-semibold text-slate-700">
                Battery: {batteryLevel}%
              </span>
            )}
            <button
              type="button"
              onClick={() => bluetoothManager.disconnect()}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-red-50 hover:bg-red-100 text-red-700 border border-red-200 rounded-lg text-xs font-semibold transition-colors"
            >
              <Unplug className="w-3.5 h-3.5" />
              <span>Disconnect</span>
            </button>
          </div>
        )}
      </div>

      {!supported && (
        <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 text-xs leading-relaxed">
          <strong>Web Bluetooth Unavailable in This Browser:</strong> Apple iOS Safari and Firefox do not expose Web Bluetooth APIs. On iPhone or unsupported browsers, use the <strong>Phone Apps Bridge</strong> or <strong>Import Health Data</strong> tabs instead.
        </div>
      )}

      {/* Action Buttons */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <button
          type="button"
          disabled={!supported || isScanning}
          onClick={() => void handleScan('universal')}
          className="flex items-center justify-center gap-2 py-3.5 px-4 bg-teal-700 hover:bg-teal-800 text-white font-semibold rounded-xl text-sm transition-colors disabled:opacity-50"
        >
          {isScanning ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              <span>Pairing...</span>
            </>
          ) : (
            <>
              <Bluetooth className="w-4 h-4" />
              <span>Universal Scan (Any BLE Device / Phone)</span>
            </>
          )}
        </button>

        <button
          type="button"
          disabled={!supported || isScanning}
          onClick={() => void handleScan('standard')}
          className="flex items-center justify-center gap-2 py-3.5 px-4 bg-white hover:bg-slate-50 text-slate-800 border border-slate-300 font-semibold rounded-xl text-sm transition-colors disabled:opacity-50"
        >
          <Heart className="w-4 h-4 text-red-600" />
          <span>Standard Medical Sensors Only</span>
        </button>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-800 text-xs font-medium">
          {error}
        </div>
      )}

      {/* Live Streaming Metrics */}
      {connectedDeviceId && (
        <div className="space-y-4 pt-2 border-t border-slate-200">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Live Bluetooth Telemetry (Persists While Navigating)
            </span>
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-700">
              <span className="w-2 h-2 rounded-full bg-emerald-600 animate-pulse" />
              <span>{status === 'reconnecting' ? 'Reconnecting...' : 'Streaming Active'}</span>
            </span>
          </div>

          {metricEntries.length === 0 ? (
            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 text-xs text-slate-600 flex items-center gap-2">
              <Activity className="w-4 h-4 text-teal-700 shrink-0" />
              <span>
                Connected to {deviceName}. Waiting for sensor notifications or use the GATT Characteristic Inspector below to map custom device channels.
              </span>
            </div>
          ) : (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              {metricEntries.map((m) => (
                <div key={m.vitalType} className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
                  <div className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-500 uppercase">
                    {m.vitalType === 'HEART_RATE' && <Heart className="w-3.5 h-3.5 text-red-600" />}
                    {m.vitalType === 'TEMPERATURE' && <Thermometer className="w-3.5 h-3.5 text-amber-600" />}
                    {m.vitalType === 'STEPS' && <Footprints className="w-3.5 h-3.5 text-blue-600" />}
                    <span>{m.vitalType.replace('_', ' ')}</span>
                  </div>
                  <div className="mt-1 text-xl font-bold font-mono text-slate-900">
                    {m.value} <span className="text-xs font-normal text-slate-500">{m.unit}</span>
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* GATT Characteristic Inspector & Mapper */}
          <div className="pt-2">
            <button
              type="button"
              onClick={() => setShowInspector((v) => !v)}
              className="inline-flex items-center gap-2 text-xs font-semibold text-slate-700 hover:text-teal-800"
            >
              <Sliders className="w-3.5 h-3.5" />
              <span>
                {showInspector ? 'Hide' : 'Inspect'} Discovered GATT Characteristics ({characteristics.length})
              </span>
            </button>

            {showInspector && (
              <div className="mt-3 border border-slate-200 rounded-xl overflow-hidden divide-y divide-slate-200">
                {characteristics.length === 0 ? (
                  <div className="p-4 text-xs text-slate-500">
                    No readable/notifying characteristics were exposed by this device. Note: phones and laptops require a GATT Peripheral app (e.g., nRF Connect Advertiser) to expose BLE services to Web Bluetooth.
                  </div>
                ) : (
                  characteristics.map((ch) => (
                    <div
                      key={ch.characteristicUuid}
                      className="p-3 bg-slate-50/70 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs"
                    >
                      <div className="space-y-0.5 min-w-0">
                        <div className="font-mono font-semibold text-slate-800 truncate">
                          Char: {ch.characteristicUuid}
                        </div>
                        <div className="font-mono text-[11px] text-slate-500 truncate">
                          Service: {ch.serviceUuid} | Props: {ch.properties.join(', ') || 'none'}
                        </div>
                        {ch.lastHex && (
                          <div className="font-mono text-[11px] text-teal-800">
                            Latest Bytes: [{ch.lastHex}] {ch.lastNumeric !== null ? `(num: ${ch.lastNumeric})` : ''}
                          </div>
                        )}
                      </div>

                      <div className="flex items-center gap-2 shrink-0">
                        {ch.properties.includes('read') && (
                          <button
                            type="button"
                            onClick={() => void bluetoothManager.readCharacteristicOnce(ch.characteristicUuid)}
                            className="inline-flex items-center gap-1 px-2.5 py-1 bg-white border border-slate-300 rounded-lg text-[11px] font-medium text-slate-700 hover:bg-slate-100"
                          >
                            <RefreshCw className="w-3 h-3" />
                            <span>Read</span>
                          </button>
                        )}
                        <select
                          value={ch.mappedVital || ''}
                          onChange={(e) => {
                            const found = VITAL_MAPPINGS.find((m) => m.value === e.target.value);
                            mapCharacteristic(ch.characteristicUuid, (e.target.value as SupportedVitalType) || '', found?.unit || '');
                          }}
                          className="px-2 py-1 bg-white border border-slate-300 rounded-lg text-[11px] text-slate-800"
                        >
                          {VITAL_MAPPINGS.map((opt) => (
                            <option key={opt.label} value={opt.value}>
                              {opt.label}
                            </option>
                          ))}
                        </select>
                      </div>
                    </div>
                  ))
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
