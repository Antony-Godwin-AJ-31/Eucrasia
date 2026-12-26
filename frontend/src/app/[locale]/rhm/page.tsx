'use client';

import React, { useEffect, useState } from 'react';
import dynamic from 'next/dynamic';
import { useRouter } from 'next/navigation';
import {
  Plus,
  Share2,
  AlertTriangle,
  Users,
  ShieldCheck,
  Bluetooth,
  Settings,
} from 'lucide-react';
import { useRHMStore } from '@/stores/rhmStore';
import { useSessionStore } from '@/stores/sessionStore';
import { Button } from '@/components/ui/Button';
import { Spinner } from '@/components/ui/Spinner';
import { SafetyScoreCard } from '@/components/modules/rhm/SafetyScoreCard';
import { MonitoringBanner } from '@/components/modules/rhm/MonitoringBanner';
import { VitalCard } from '@/components/modules/rhm/VitalCard';
import { DeviceCard } from '@/components/modules/rhm/DeviceCard';
import { LastSeenCard } from '@/components/modules/rhm/LastSeenCard';
import { FallDetectionModal } from '@/components/modules/rhm/FallDetectionModal';
import { InactivityModal } from '@/components/modules/rhm/InactivityModal';
import { CheckInModal } from '@/components/modules/rhm/CheckInModal';

const ShareCaregiverModal = dynamic(
  () => import('@/components/modules/rhm/ShareCaregiverModal'),
  { ssr: false }
);

export default function RHMDashboardPage({ params: { locale } }: { params: { locale: string } }) {
  const router = useRouter();
  const [isShareModalOpen, setIsShareModalOpen] = useState(false);

  const sessionId = useSessionStore((s) => s.sessionId);
  const initSession = useSessionStore((s) => s.initSession);

  const dashboard = useRHMStore((s) => s.dashboard);
  const sharings = useRHMStore((s) => s.sharings);
  const contacts = useRHMStore((s) => s.contacts);
  const events = useRHMStore((s) => s.events);
  const isDashboardLoading = useRHMStore((s) => s.isDashboardLoading);
  const fetchDashboard = useRHMStore((s) => s.fetchDashboard);
  const fetchSharings = useRHMStore((s) => s.fetchSharings);
  const fetchContacts = useRHMStore((s) => s.fetchContacts);
  const fetchEvents = useRHMStore((s) => s.fetchEvents);

  useEffect(() => {
    void initSession().catch(() => {});
    void fetchDashboard();
    void fetchSharings();
    void fetchContacts();
    void fetchEvents();

    const refresh = window.setInterval(() => {
      if (document.visibilityState === 'visible') {
        void fetchDashboard();
        void fetchEvents();
      }
    }, 15000);
    return () => window.clearInterval(refresh);
  }, [initSession, fetchDashboard, fetchSharings, fetchContacts, fetchEvents]);

  // Live WebSocket updates for this patient's RHM stream
  useEffect(() => {
    if (!sessionId) return;
    let ws: WebSocket | null = null;
    try {
      const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const wsHost = process.env.NEXT_PUBLIC_API_URL
        ? process.env.NEXT_PUBLIC_API_URL.replace(/^http/, 'ws')
        : `${wsProtocol}//${window.location.hostname}:8000`;
      ws = new WebSocket(`${wsHost}/api/v1/ws/rhm/${sessionId}`);
      ws.onmessage = () => {
        void fetchDashboard();
        void fetchEvents();
        void fetchSharings();
      };
    } catch {}

    return () => {
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.close();
      }
    };
  }, [sessionId, fetchDashboard, fetchEvents, fetchSharings]);

  if (isDashboardLoading && !dashboard) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50">
        <Spinner className="w-8 h-8 text-teal-700" />
      </div>
    );
  }

  if (!dashboard) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center bg-slate-50 p-6">
        <div className="bg-white text-slate-900 p-6 rounded-2xl border border-rose-200 max-w-md w-full shadow-sm">
          <h2 className="font-bold text-rose-800 mb-2">Health Monitor Temporarily Unavailable</h2>
          <p className="text-sm text-slate-600 mb-4">
            We could not load your latest monitoring dashboard. Verify the backend connection and try again.
          </p>
          <Button onClick={() => fetchDashboard()} variant="primary">
            Retry Load
          </Button>
        </div>
      </div>
    );
  }

  const activeCaregivers = sharings.filter((s) => s.share_type === 'CAREGIVER' && s.is_active);
  const hasLinkedCaregiver = activeCaregivers.length > 0 || contacts.length > 0;
  const activeFallEvent = events.find((e) => e.event_type === 'FALL' && e.status === 'ACTIVE');
  const activeInactivityEvent = events.find((e) => e.event_type === 'INACTIVITY' && e.status === 'ACTIVE');
  const activeCheckinEvent = events.find((e) => e.event_type === 'MISSED_CHECKIN' && e.status === 'ACTIVE');

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 pb-24">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
        {/* Header */}
        <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-teal-700 mb-1">
              Remote Health Monitoring
            </p>
            <h1 className="text-2xl font-bold text-slate-900">Health Monitor</h1>
            <p className="text-sm text-slate-600 mt-0.5">
              Live biometric streams from Bluetooth sensors, device health apps, and caregiver linkage.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              onClick={() => setIsShareModalOpen(true)}
              className="inline-flex items-center gap-2 px-4 py-2.5 bg-emerald-700 hover:bg-emerald-800 text-white rounded-xl text-xs font-semibold shadow-sm"
            >
              <Share2 className="w-4 h-4" />
              Pair Caregiver
            </button>
            <button
              onClick={() => router.push(`/${locale}/rhm/devices/add`)}
              className="inline-flex items-center gap-2 px-4 py-2.5 bg-teal-700 hover:bg-teal-800 text-white rounded-xl text-xs font-semibold shadow-sm"
            >
              <Plus className="w-4 h-4" />
              Connect Wearable / App
            </button>
            <button
              onClick={() => router.push(`/${locale}/rhm/settings`)}
              className="inline-flex items-center gap-1.5 px-3 py-2.5 bg-white border border-slate-300 hover:bg-slate-50 text-slate-700 rounded-xl text-xs font-semibold"
            >
              <Settings className="w-4 h-4" /> Settings
            </button>
          </div>
        </div>

        {/* Linkage 3 Mandatory Caregiver Pairing Banner */}
        {!hasLinkedCaregiver ? (
          <div className="bg-amber-50 border border-amber-300 rounded-2xl p-5 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
            <div className="flex items-start gap-3">
              <AlertTriangle className="w-5 h-5 text-amber-700 mt-0.5 shrink-0" />
              <div>
                <h2 className="text-sm font-bold text-slate-900">
                  Action Required: Link a Caregiver to Complete Your Safety Network
                </h2>
                <p className="text-xs text-slate-700 mt-0.5">
                  Every Health Monitor account requires at least one paired caregiver to receive fall, abnormal vital, and SOS alerts.
                </p>
              </div>
            </div>
            <button
              onClick={() => setIsShareModalOpen(true)}
              className="px-4 py-2 bg-amber-700 hover:bg-amber-800 text-white text-xs font-semibold rounded-xl shrink-0"
            >
              Generate 6-Char Pairing Code
            </button>
          </div>
        ) : (
          <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-4 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <ShieldCheck className="w-5 h-5 text-emerald-700 shrink-0" />
              <div className="text-xs">
                <span className="font-bold text-emerald-900">Caregiver Linkage Active: </span>
                <span className="text-emerald-800">
                  {activeCaregivers.length > 0
                    ? activeCaregivers.map((c) => c.recipient_contact || c.recipient_name).join(', ')
                    : contacts.map((c) => `${c.name} (${c.phone})`).join(', ')}
                </span>
              </div>
            </div>
            <button
              onClick={() => setIsShareModalOpen(true)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-white border border-emerald-300 text-emerald-800 hover:bg-emerald-100 rounded-lg text-xs font-semibold"
            >
              <Users className="w-3.5 h-3.5" /> Manage Pairing
            </button>
          </div>
        )}

        {/* Main Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-1 space-y-6">
            <SafetyScoreCard
              status={
                dashboard.safety_status as
                  | 'NORMAL'
                  | 'ATTENTION'
                  | 'CRITICAL'
                  | 'MONITORING_UNAVAILABLE'
              }
            />
            <LastSeenCard
              timestamp={dashboard.last_seen_at || null}
              sourceDevice={dashboard.last_seen_device || null}
              eventType={dashboard.last_seen_event_type || null}
            />
          </div>

          <div className="lg:col-span-2 space-y-6">
            <MonitoringBanner
              status={dashboard.monitoring_status as 'UNAVAILABLE' | 'ACTIVE' | 'PAUSED' | 'DISABLED'}
              pauseReason={dashboard.monitoring_pause_reason ?? null}
            />

            {/* Vital Signs */}
            <section>
              <h2 className="text-base font-bold text-slate-900 mb-3">Vital Signs & Telemetry</h2>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {dashboard.vitals &&
                  dashboard.vitals.map((vital: any) => (
                    <VitalCard
                      key={vital.vital_type}
                      type={vital.vital_type}
                      label={vital.vital_type}
                      value={vital.value ?? null}
                      unit={vital.unit || ''}
                      measuredAt={vital.measured_at || null}
                      source={vital.source || null}
                      quality={vital.measurement_quality || 'UNKNOWN'}
                      trend={vital.trend || null}
                      hasData={vital.value !== null && vital.value !== undefined}
                    />
                  ))}
              </div>
            </section>

            {/* Connected Wearables */}
            <section>
              <div className="flex items-center justify-between mb-3">
                <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                  <Bluetooth className="w-4 h-4 text-teal-700" /> Connected Wearables & Health Apps
                </h2>
                <button
                  onClick={() => router.push(`/${locale}/rhm/devices`)}
                  className="text-xs font-semibold text-teal-700 hover:text-teal-900"
                >
                  Manage all devices
                </button>
              </div>

              {dashboard.devices && dashboard.devices.length > 0 ? (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  {dashboard.devices.slice(0, 4).map((device: any) => (
                    <DeviceCard
                      key={device.id}
                      device={{
                        id: device.id,
                        name: device.device_name,
                        type: device.device_type,
                        batteryLevel: device.battery_level,
                        connectionState: device.connection_state,
                        lastSync: device.last_sync_at,
                      }}
                    />
                  ))}
                </div>
              ) : (
                <div className="p-8 bg-white border border-slate-200 rounded-2xl text-center space-y-3">
                  <p className="text-sm text-slate-600">
                    No Bluetooth device or mobile health app connected yet.
                  </p>
                  <button
                    onClick={() => router.push(`/${locale}/rhm/devices/add`)}
                    className="px-4 py-2 bg-teal-700 hover:bg-teal-800 text-white rounded-xl text-xs font-semibold"
                  >
                    Connect Bluetooth or App Data
                  </button>
                </div>
              )}
            </section>
          </div>
        </div>
      </div>

      {isShareModalOpen && (
        <ShareCaregiverModal
          isOpen={isShareModalOpen}
          onClose={() => setIsShareModalOpen(false)}
          onPairedOrContactAdded={() => {
            void fetchSharings();
            void fetchContacts();
          }}
        />
      )}

      {activeFallEvent && <FallDetectionModal />}
      {!activeFallEvent && activeInactivityEvent && <InactivityModal />}
      {!activeFallEvent && !activeInactivityEvent && activeCheckinEvent && <CheckInModal />}
    </div>
  );
}
