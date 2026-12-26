"use client";

import React, { useState, useEffect } from 'react';
import {
  Bluetooth,
  Smartphone,
  Activity,
  ClipboardPlus,
  MapPin,
  Footprints,
  CheckCircle2,
  Loader2,
} from 'lucide-react';
import BluetoothScanner from './BluetoothScanner';
import HealthPlatformConnect from './HealthPlatformConnect';
import { rhmApi } from '@/lib/api/rhm';
import { useRHMStore } from '@/stores/rhmStore';

interface AddDeviceWizardProps {
  onComplete: () => void;
  onCancel: () => void;
}

type HubTab = 'bluetooth' | 'apps' | 'phone_sensors' | 'manual';

const MANUAL_VITALS = [
  { type: 'HEART_RATE', label: 'Heart Rate', unit: 'bpm', placeholder: '74' },
  { type: 'SPO2', label: 'Blood Oxygen (SpO2)', unit: '%', placeholder: '98' },
  { type: 'BP_SYSTOLIC', label: 'Systolic Blood Pressure', unit: 'mmhg', placeholder: '120' },
  { type: 'BP_DIASTOLIC', label: 'Diastolic Blood Pressure', unit: 'mmhg', placeholder: '80' },
  { type: 'TEMPERATURE', label: 'Body Temperature (C)', unit: 'celsius', placeholder: '36.8' },
  { type: 'BLOOD_GLUCOSE', label: 'Blood Glucose', unit: 'mg/dl', placeholder: '105' },
  { type: 'STEPS', label: 'Daily Steps', unit: 'steps', placeholder: '6500' },
];

export default function AddDeviceWizard({ onComplete }: AddDeviceWizardProps) {
  const [activeTab, setActiveTab] = useState<HubTab>('bluetooth');
  const fetchDashboard = useRHMStore((state: any) => state.fetchDashboard);

  // Phone sensor state
  const [motionActive, setMotionActive] = useState(false);
  const [stepDeltaCount, setStepDeltaCount] = useState(0);
  const [gpsStatus, setGpsStatus] = useState<string>('');
  const [sensorErr, setSensorErr] = useState<string>('');

  // Manual entry state
  const [vitalType, setVitalType] = useState('HEART_RATE');
  const [vitalVal, setVitalVal] = useState('');
  const [vitalContext, setVitalContext] = useState('RESTING');
  const [submittingManual, setSubmittingManual] = useState(false);
  const [manualSuccess, setManualSuccess] = useState('');
  const [manualError, setManualError] = useState('');

  useEffect(() => {
    if (!motionActive || typeof window === 'undefined') return;
    let lastPeak = 0;
    let stepsLocal = 0;

    const handleMotion = (e: DeviceMotionEvent) => {
      const acc = e.accelerationIncludingGravity;
      if (!acc) return;
      const mag = Math.sqrt((acc.x || 0) ** 2 + (acc.y || 0) ** 2 + (acc.z || 0) ** 2);
      const now = Date.now();
      if (mag > 12.2 && now - lastPeak > 380) {
        lastPeak = now;
        stepsLocal += 1;
        setStepDeltaCount(stepsLocal);
      }
    };

    window.addEventListener('devicemotion', handleMotion);
    return () => window.removeEventListener('devicemotion', handleMotion);
  }, [motionActive]);

  const toggleMotionSensor = async () => {
    setSensorErr('');
    if (motionActive) {
      setMotionActive(false);
      if (stepDeltaCount > 0) {
        await rhmApi.ingestReading({
          vital_type: 'STEPS',
          value: stepDeltaCount,
          unit: 'steps',
          measurement_quality: 'VALID',
          source: 'Phone Motion Sensor',
          source_metadata: { context: 'ACTIVE' },
          measured_at: new Date().toISOString(),
        }).catch(() => {});
        void fetchDashboard();
      }
      return;
    }

    try {
      const dme: any = typeof window !== 'undefined' ? window.DeviceMotionEvent : null;
      if (dme && typeof dme.requestPermission === 'function') {
        const res = await dme.requestPermission();
        if (res !== 'granted') {
          setSensorErr('Motion sensor permission was denied.');
          return;
        }
      }
      setMotionActive(true);
    } catch {
      setSensorErr('Accelerometer permission not available in this desktop browser.');
    }
  };

  const syncPhoneGpsNow = () => {
    setSensorErr('');
    if (!navigator.geolocation) {
      setSensorErr('Geolocation unavailable.');
      return;
    }
    setGpsStatus('Acquiring GPS...');
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        try {
          await rhmApi.syncLocation(pos.coords.latitude, pos.coords.longitude, pos.coords.accuracy);
          setGpsStatus(`Shared (${pos.coords.latitude.toFixed(4)}, ${pos.coords.longitude.toFixed(4)})`);
        } catch {
          setSensorErr('Could not send GPS coordinates to server.');
          setGpsStatus('');
        }
      },
      (err) => {
        setSensorErr(err.message || 'Location permission denied.');
        setGpsStatus('');
      },
      { enableHighAccuracy: true, timeout: 8000 }
    );
  };

  const handleManualSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const num = parseFloat(vitalVal);
    if (Number.isNaN(num)) {
      setManualError('Enter a valid numeric reading.');
      return;
    }
    const meta = MANUAL_VITALS.find((v) => v.type === vitalType)!;
    setSubmittingManual(true);
    setManualError('');
    setManualSuccess('');

    try {
      await rhmApi.ingestReading({
        vital_type: meta.type,
        value: num,
        unit: meta.unit,
        measurement_quality: 'VALID',
        source: 'Manual Clinical Device Entry',
        source_metadata: { context: vitalContext },
        measured_at: new Date().toISOString(),
      });
      await fetchDashboard();
      setManualSuccess(`Recorded ${meta.label}: ${num} ${meta.unit}.`);
      setVitalVal('');
    } catch (err: any) {
      setManualError(err?.response?.data?.detail || 'Failed to save vital reading.');
    } finally {
      setSubmittingManual(false);
    }
  };

  const selectedMeta = MANUAL_VITALS.find((v) => v.type === vitalType)!;

  return (
    <div className="space-y-6">
      {/* 4-Tab Selector */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-2.5">
        <button
          type="button"
          onClick={() => setActiveTab('bluetooth')}
          className={`p-3.5 rounded-xl border text-left transition-colors ${
            activeTab === 'bluetooth'
              ? 'bg-teal-50 border-teal-700 text-teal-900'
              : 'bg-white border-slate-200 text-slate-700 hover:bg-slate-50'
          }`}
        >
          <Bluetooth className="w-4 h-4 text-teal-700 mb-1.5" />
          <div className="text-xs font-bold">Bluetooth (Any Device)</div>
          <div className="text-[11px] text-slate-500">Watches, bands, sensors, phones</div>
        </button>

        <button
          type="button"
          onClick={() => setActiveTab('apps')}
          className={`p-3.5 rounded-xl border text-left transition-colors ${
            activeTab === 'apps'
              ? 'bg-teal-50 border-teal-700 text-teal-900'
              : 'bg-white border-slate-200 text-slate-700 hover:bg-slate-50'
          }`}
        >
          <Smartphone className="w-4 h-4 text-blue-700 mb-1.5" />
          <div className="text-xs font-bold">Phone Apps & Export</div>
          <div className="text-[11px] text-slate-500">Apple Health, Health Connect, CSV</div>
        </button>

        <button
          type="button"
          onClick={() => setActiveTab('phone_sensors')}
          className={`p-3.5 rounded-xl border text-left transition-colors ${
            activeTab === 'phone_sensors'
              ? 'bg-teal-50 border-teal-700 text-teal-900'
              : 'bg-white border-slate-200 text-slate-700 hover:bg-slate-50'
          }`}
        >
          <Activity className="w-4 h-4 text-emerald-700 mb-1.5" />
          <div className="text-xs font-bold">Phone Live Sensors</div>
          <div className="text-[11px] text-slate-500">Browser motion & GPS sync</div>
        </button>

        <button
          type="button"
          onClick={() => setActiveTab('manual')}
          className={`p-3.5 rounded-xl border text-left transition-colors ${
            activeTab === 'manual'
              ? 'bg-teal-50 border-teal-700 text-teal-900'
              : 'bg-white border-slate-200 text-slate-700 hover:bg-slate-50'
          }`}
        >
          <ClipboardPlus className="w-4 h-4 text-slate-700 mb-1.5" />
          <div className="text-xs font-bold">Manual Vital Log</div>
          <div className="text-[11px] text-slate-500">Home BP cuff, oximeter, thermometer</div>
        </button>
      </div>

      {activeTab === 'bluetooth' && (
        <BluetoothScanner
          onSelectDevice={() => {
            void fetchDashboard();
          }}
        />
      )}

      {activeTab === 'apps' && <HealthPlatformConnect onComplete={onComplete} />}

      {activeTab === 'phone_sensors' && (
        <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-5">
          <div>
            <h3 className="text-lg font-bold text-slate-900">Mobile Browser Companion Sensors</h3>
            <p className="text-xs text-slate-600 mt-1">
              Use your phone browser hardware directly to count steps via accelerometer and share real GPS coordinates with your linked caregiver.
            </p>
          </div>

          {sensorErr && (
            <div className="p-3 bg-amber-50 border border-amber-200 rounded-xl text-xs text-amber-900">
              {sensorErr}
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 font-semibold text-sm text-slate-900">
                  <Footprints className="w-4 h-4 text-teal-700" />
                  <span>Motion Pedometer</span>
                </div>
                <span className="font-mono text-sm font-bold text-slate-900">{stepDeltaCount} steps</span>
              </div>
              <button
                type="button"
                onClick={() => void toggleMotionSensor()}
                className={`w-full py-2.5 px-4 rounded-xl text-xs font-semibold transition-colors ${
                  motionActive
                    ? 'bg-red-600 hover:bg-red-700 text-white'
                    : 'bg-teal-700 hover:bg-teal-800 text-white'
                }`}
              >
                {motionActive ? 'Stop & Save Steps' : 'Start Motion Tracking'}
              </button>
            </div>

            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 font-semibold text-sm text-slate-900">
                  <MapPin className="w-4 h-4 text-blue-700" />
                  <span>Caregiver Location Sync</span>
                </div>
              </div>
              <p className="text-xs text-slate-600">
                {gpsStatus || 'Send current phone GPS coordinates to your linked caregiver portal.'}
              </p>
              <button
                type="button"
                onClick={syncPhoneGpsNow}
                className="w-full py-2.5 px-4 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold transition-colors"
              >
                Share Current Phone GPS
              </button>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'manual' && (
        <form onSubmit={handleManualSubmit} className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-4">
          <div>
            <h3 className="text-lg font-bold text-slate-900">Log Reading From Home Medical Device</h3>
            <p className="text-xs text-slate-600 mt-1">
              Record readings from non-Bluetooth home cuffs, finger pulse oximeters, thermometers, or glucometers. Threshold alerts run automatically.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Vital Sign</label>
              <select
                value={vitalType}
                onChange={(e) => setVitalType(e.target.value)}
                className="w-full px-3 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-sm text-slate-900"
              >
                {MANUAL_VITALS.map((v) => (
                  <option key={v.type} value={v.type}>
                    {v.label} ({v.unit})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Reading ({selectedMeta.unit})
              </label>
              <input
                type="number"
                step="0.1"
                value={vitalVal}
                onChange={(e) => setVitalVal(e.target.value)}
                placeholder={selectedMeta.placeholder}
                required
                className="w-full px-3 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-sm text-slate-900 focus:outline-none focus:border-teal-600 focus:bg-white"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Context</label>
              <select
                value={vitalContext}
                onChange={(e) => setVitalContext(e.target.value)}
                className="w-full px-3 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-sm text-slate-900"
              >
                <option value="RESTING">Resting</option>
                <option value="ACTIVE">After Activity / Exercise</option>
                <option value="SLEEPING">Waking / Sleep</option>
              </select>
            </div>
          </div>

          {manualError && (
            <div className="p-3 bg-red-50 border border-red-200 rounded-xl text-xs text-red-800">{manualError}</div>
          )}
          {manualSuccess && (
            <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-xl text-xs text-emerald-800 flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4" />
              <span>{manualSuccess}</span>
            </div>
          )}

          <div className="flex items-center gap-3">
            <button
              type="submit"
              disabled={submittingManual}
              className="inline-flex items-center gap-2 px-5 py-2.5 bg-teal-700 hover:bg-teal-800 text-white text-sm font-semibold rounded-xl disabled:opacity-50"
            >
              {submittingManual && <Loader2 className="w-4 h-4 animate-spin" />}
              <span>Save Vital Reading</span>
            </button>
            <button
              type="button"
              onClick={onComplete}
              className="px-4 py-2.5 text-xs font-semibold text-slate-600 hover:text-slate-900"
            >
              Done
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
