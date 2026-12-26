'use client';

import React, { useCallback, useEffect, useState } from 'react';
import dynamic from 'next/dynamic';
import { useParams, useRouter, useSearchParams } from 'next/navigation';
import {
  HeartPulse,
  Mail,
  ShieldAlert,
  LogOut,
  CheckCircle,
  ArrowRight,
  MapPin,
  Users,
  KeyRound,
  RefreshCw,
  Phone,
  Ambulance,
  Check,
  AlertTriangle,
} from 'lucide-react';
import { GoogleLogin } from '@react-oauth/google';
import * as rhmApi from '@/lib/api/rhm';
import { requestOtp, verifyOtp, getMe, logout, googleLogin } from '@/lib/api/auth';
import { SafetyScoreCard } from '@/components/modules/rhm/SafetyScoreCard';
import { LastSeenCard } from '@/components/modules/rhm/LastSeenCard';

const CaregiverLocationMap = dynamic(
  () => import('@/components/modules/rhm/CaregiverLocationMap'),
  { ssr: false }
);

interface LinkedPatient {
  patient_id: string;
  patient_name: string;
  relationship?: string;
  priority?: number;
}

export default function CaregiverPage() {
  const params = useParams();
  const locale = (params?.locale as string) || 'en';
  const router = useRouter();
  const searchParams = useSearchParams();

  // Auth state
  const [caregiverEmail, setCaregiverEmail] = useState<string | null>(null);
  const [emailInput, setEmailInput] = useState('');
  const [otpInput, setOtpInput] = useState('');
  const [otpSent, setOtpSent] = useState(false);
  const [authLoading, setAuthLoading] = useState(false);
  const [authError, setAuthError] = useState<string | null>(null);

  // Linked patients
  const [linkedPatients, setLinkedPatients] = useState<LinkedPatient[]>([]);
  const [selectedPatientId, setSelectedPatientId] = useState<string>('');

  // Pairing PIN
  const [pinInput, setPinInput] = useState('');
  const [pinStatus, setPinStatus] = useState<string | null>(null);
  const [isClaimingPin, setIsClaimingPin] = useState(false);

  // Patient telemetry state
  const [dashboard, setDashboard] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const [acknowledgingId, setAcknowledgingId] = useState<string | null>(null);
  const [updatingEmergencyToggle, setUpdatingEmergencyToggle] = useState(false);
  const [triggeringEmergency, setTriggeringEmergency] = useState(false);

  const fetchPatientData = useCallback(async (id: string, quiet = false) => {
    const accessCode = id.trim();
    if (!accessCode) return;
    if (!quiet) setLoading(true);
    try {
      const data = await rhmApi.getPatientRHM(accessCode);
      setDashboard(data);
      setLastUpdated(new Date());
      setError(null);
    } catch (err: any) {
      if (!quiet) {
        setError(
          err?.response?.data?.detail ||
            'Could not open this patient view. Pair with the patient first using their 6-character code.'
        );
      }
    } finally {
      if (!quiet) setLoading(false);
    }
  }, []);

  const loadCaregiverPatients = useCallback(async () => {
    try {
      const data = await rhmApi.getCaregiverPatients();
      const pts: LinkedPatient[] = data?.patients || [];
      setLinkedPatients(pts);
      if (pts.length > 0 && !selectedPatientId) {
        const firstId = pts[0].patient_id;
        setSelectedPatientId(firstId);
        void fetchPatientData(firstId);
      }
    } catch {}
  }, [selectedPatientId, fetchPatientData]);

  // Check persistent session on mount
  useEffect(() => {
    const checkSession = async () => {
      try {
        const user = await getMe();
        if (user && String(user.role).toLowerCase() === 'caregiver') {
          setCaregiverEmail(user.email || user.full_name || 'Caregiver');
          void loadCaregiverPatients();
        }
      } catch {}
    };
    void checkSession();
  }, [loadCaregiverPatients]);

  // Handle ?pin= or ?patient_id=
  useEffect(() => {
    const urlPin = searchParams?.get('pin');
    const urlPatientId = searchParams?.get('patient_id');

    if (urlPin) {
      setPinInput(urlPin);
      if (caregiverEmail) {
        void handleClaimPin(urlPin);
      }
    } else if (urlPatientId) {
      setSelectedPatientId(urlPatientId);
      if (caregiverEmail) {
        void fetchPatientData(urlPatientId);
      }
    }
  }, [searchParams, caregiverEmail]);

  const handleGoogleSuccess = async (credentialResponse: any) => {
    setAuthLoading(true);
    setAuthError(null);
    try {
      if (!credentialResponse?.credential) {
        throw new Error('No credential received from Google');
      }
      const res = await googleLogin(credentialResponse.credential, 'caregiver');
      if (res?.access_token && typeof window !== 'undefined') {
        localStorage.setItem('caregiver_access_token', res.access_token);
      }
      const user = await getMe();
      setCaregiverEmail(user.email || user.full_name || 'Caregiver');
      await loadCaregiverPatients();
    } catch (err: any) {
      setAuthError(err.response?.data?.detail || 'Google sign-in failed. Please try again.');
    } finally {
      setAuthLoading(false);
    }
  };

  const handleRequestOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!emailInput.trim()) return;
    setAuthLoading(true);
    setAuthError(null);
    try {
      await requestOtp(emailInput.trim().toLowerCase(), 'caregiver');
      setOtpSent(true);
    } catch (err: any) {
      setAuthError(err.response?.data?.detail || 'Failed to send verification OTP.');
    } finally {
      setAuthLoading(false);
    }
  };

  const handleVerifyOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!otpInput.trim()) return;
    setAuthLoading(true);
    setAuthError(null);
    try {
      const res = await verifyOtp(emailInput.trim().toLowerCase(), otpInput.trim(), 'caregiver');
      if (res?.access_token && typeof window !== 'undefined') {
        localStorage.setItem('caregiver_access_token', res.access_token);
      }
      setCaregiverEmail(emailInput.trim().toLowerCase());
      setOtpSent(false);
      await loadCaregiverPatients();
    } catch (err: any) {
      setAuthError(err.response?.data?.detail || 'Invalid or expired OTP code.');
    } finally {
      setAuthLoading(false);
    }
  };

  const handleClaimPin = async (explicitPin?: string) => {
    const pin = (explicitPin || pinInput).trim();
    if (!pin) return;
    setIsClaimingPin(true);
    setPinStatus(null);
    try {
      const res = await rhmApi.claimPairingPin(pin);
      setPinStatus(res.message || 'Successfully paired with patient.');
      setSelectedPatientId(res.patient_id);
      await loadCaregiverPatients();
      await fetchPatientData(res.patient_id);
      setPinInput('');
    } catch (err: any) {
      setPinStatus(err.response?.data?.detail || 'Invalid or expired pairing code.');
    } finally {
      setIsClaimingPin(false);
    }
  };

  const handleLogout = async () => {
    try {
      await logout();
    } catch {}
    if (typeof window !== 'undefined') {
      localStorage.removeItem('caregiver_access_token');
    }
    setCaregiverEmail(null);
    setDashboard(null);
    setLinkedPatients([]);
  };

  const handleAcknowledgeAlert = async (eventId: string) => {
    if (!selectedPatientId) return;
    setAcknowledgingId(eventId);
    try {
      await rhmApi.acknowledgeAsCaregiver(selectedPatientId, eventId);
      await fetchPatientData(selectedPatientId, true);
    } catch {
      alert('Failed to acknowledge alert.');
    } finally {
      setAcknowledgingId(null);
    }
  };

  const handleToggleEmergencyEscalation = async (enabled: boolean) => {
    if (!selectedPatientId || updatingEmergencyToggle) return;
    setUpdatingEmergencyToggle(true);
    try {
      const updated = await rhmApi.updateCaregiverEmergencySetting(selectedPatientId, enabled);
      setDashboard((prev: any) =>
        prev ? { ...prev, caregiver_emergency_enabled: updated.caregiver_emergency_enabled } : prev
      );
    } catch {
      alert('Failed to update emergency escalation preference.');
    } finally {
      setUpdatingEmergencyToggle(false);
    }
  };

  const handleEscalateEmergency = async () => {
    if (!selectedPatientId || triggeringEmergency) return;
    setTriggeringEmergency(true);
    try {
      const res = await rhmApi.triggerCaregiverEmergency(selectedPatientId);
      const lat = res?.location?.latitude ?? dashboard?.location?.latitude;
      const lng = res?.location?.longitude ?? dashboard?.location?.longitude;
      const activePatient = linkedPatients.find((p) => p.patient_id === selectedPatientId);
      const patientName = activePatient?.patient_name || 'Paired Patient';

      const query = new URLSearchParams();
      if (lat && lng) {
        query.set('lat', String(lat));
        query.set('lng', String(lng));
      }
      query.set('patientName', patientName);
      router.push(`/${locale}/emergency?${query.toString()}`);
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Failed to escalate emergency.');
    } finally {
      setTriggeringEmergency(false);
    }
  };

  // Real-time WebSocket listeners for patient & caregiver channel
  useEffect(() => {
    if (!caregiverEmail || !selectedPatientId.trim()) return;

    let wsPatient: WebSocket | null = null;
    let wsCaregiver: WebSocket | null = null;
    try {
      const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const wsHost = process.env.NEXT_PUBLIC_API_URL
        ? process.env.NEXT_PUBLIC_API_URL.replace(/^http/, 'ws')
        : `${wsProtocol}//${window.location.hostname}:8000`;

      wsPatient = new WebSocket(`${wsHost}/api/v1/ws/rhm/${selectedPatientId}`);
      wsPatient.onmessage = () => void fetchPatientData(selectedPatientId, true);

      wsCaregiver = new WebSocket(
        `${wsHost}/api/v1/ws/caregiver/${encodeURIComponent(caregiverEmail.toLowerCase())}`
      );
      wsCaregiver.onmessage = () => void fetchPatientData(selectedPatientId, true);
    } catch {}

    const timer = window.setInterval(() => {
      if (document.visibilityState === 'visible') void fetchPatientData(selectedPatientId, true);
    }, 15000);

    return () => {
      window.clearInterval(timer);
      if (wsPatient && wsPatient.readyState === WebSocket.OPEN) wsPatient.close();
      if (wsCaregiver && wsCaregiver.readyState === WebSocket.OPEN) wsCaregiver.close();
    };
  }, [caregiverEmail, selectedPatientId, fetchPatientData]);

  // Login Screen
  if (!caregiverEmail) {
    return (
      <div className="min-h-screen bg-slate-50 py-12 px-4">
        <div className="max-w-md mx-auto bg-white border border-slate-200 rounded-2xl p-8 shadow-sm text-slate-900">
          <div className="flex items-center gap-3 mb-5">
            <div className="p-2.5 bg-teal-50 border border-teal-200 rounded-xl text-teal-700">
              <ShieldAlert className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-slate-900">Caregiver Portal</h1>
              <p className="text-xs text-slate-500">Paired Family & Patient Monitoring</p>
            </div>
          </div>

          <p className="text-sm text-slate-600 mb-6">
            Sign in with your Gmail or Email OTP to view live vitals, GPS location, and optional emergency alerts for paired patients.
          </p>

          {authError && (
            <div className="mb-4 p-3 bg-rose-50 border border-rose-200 text-rose-800 text-xs rounded-xl">
              {authError}
            </div>
          )}

          {!otpSent ? (
            <div className="space-y-5">
              <div className="flex justify-center">
                <GoogleLogin
                  onSuccess={handleGoogleSuccess}
                  onError={() => setAuthError('Google sign-in was cancelled or failed.')}
                  shape="pill"
                  size="large"
                  text="continue_with"
                />
              </div>

              <div className="relative">
                <div className="absolute inset-0 flex items-center">
                  <div className="w-full border-t border-slate-200" />
                </div>
                <div className="relative flex justify-center text-xs uppercase">
                  <span className="bg-white px-2 text-slate-500 font-medium">Or Email OTP</span>
                </div>
              </div>

              <form onSubmit={handleRequestOtp} className="space-y-4">
                <div>
                  <label className="block text-xs font-semibold uppercase text-slate-600 mb-1.5">
                    Caregiver Email Address
                  </label>
                  <div className="relative">
                    <Mail className="w-4 h-4 absolute left-3 top-3 text-slate-400" />
                    <input
                      type="email"
                      required
                      placeholder="caregiver@gmail.com"
                      value={emailInput}
                      onChange={(e) => setEmailInput(e.target.value)}
                      className="w-full pl-9 pr-4 py-2.5 bg-white border border-slate-300 rounded-xl text-slate-900 placeholder-slate-400 focus:outline-none focus:border-teal-600 text-sm"
                    />
                  </div>
                </div>
                <button
                  type="submit"
                  disabled={authLoading || !emailInput.trim()}
                  className="w-full py-2.5 bg-teal-700 hover:bg-teal-800 text-white font-semibold rounded-xl text-sm transition-colors disabled:opacity-50 inline-flex items-center justify-center gap-2"
                >
                  {authLoading ? 'Sending OTP...' : <>Send Verification Code <ArrowRight className="w-4 h-4" /></>}
                </button>
              </form>
            </div>
          ) : (
            <form onSubmit={handleVerifyOtp} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold uppercase text-slate-600 mb-1.5">
                  Enter 6-digit code sent to <span className="text-teal-700">{emailInput}</span>
                </label>
                <input
                  type="text"
                  maxLength={6}
                  required
                  autoFocus
                  placeholder="123456"
                  value={otpInput}
                  onChange={(e) => setOtpInput(e.target.value.replace(/\D/g, ''))}
                  className="w-full text-center text-2xl tracking-widest py-3 px-4 rounded-xl bg-white border border-slate-300 text-slate-900 font-mono focus:border-teal-600 outline-none"
                />
              </div>
              <button
                type="submit"
                disabled={authLoading || otpInput.length < 6}
                className="w-full py-2.5 bg-teal-700 hover:bg-teal-800 text-white font-semibold rounded-xl text-sm disabled:opacity-50 inline-flex items-center justify-center gap-2"
              >
                {authLoading ? 'Verifying...' : <>Verify & Open Portal <CheckCircle className="w-4 h-4" /></>}
              </button>
              <button
                type="button"
                onClick={() => {
                  setOtpSent(false);
                  setOtpInput('');
                }}
                className="w-full text-center text-xs text-slate-500 hover:text-slate-800"
              >
                Use a different email
              </button>
            </form>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 pb-24">
      <div className="max-w-6xl mx-auto p-6 md:p-8 space-y-6">
        {/* Header */}
        <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2.5">
              <HeartPulse className="w-6 h-6 text-teal-700" />
              Caregiver Safety Portal
            </h1>
            <p className="text-xs text-slate-600 mt-1">
              Signed in as <span className="font-semibold text-teal-800">{caregiverEmail}</span>
            </p>
          </div>
          <button
            onClick={handleLogout}
            className="self-start sm:self-center px-3.5 py-2 border border-slate-300 hover:bg-slate-100 text-slate-700 rounded-xl text-xs font-semibold inline-flex items-center gap-1.5"
          >
            <LogOut className="w-3.5 h-3.5" /> Log out
          </button>
        </div>

        {/* Paired Patients & PIN Claim */}
        <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <Users className="w-5 h-5 text-teal-700" />
              <div>
                <h2 className="text-base font-bold text-slate-900">Paired Patients</h2>
                <p className="text-xs text-slate-500">
                  Linkage 3 (Mandatory): Pair with a patient using their 6-character code or emergency contact invite.
                </p>
              </div>
            </div>
            <button
              onClick={() => void loadCaregiverPatients()}
              className="text-xs font-semibold text-slate-600 hover:text-slate-900 inline-flex items-center gap-1"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Refresh List
            </button>
          </div>

          {linkedPatients.length > 0 ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
              {linkedPatients.map((p) => {
                const isSelected = selectedPatientId === p.patient_id;
                return (
                  <button
                    key={p.patient_id}
                    onClick={() => {
                      setSelectedPatientId(p.patient_id);
                      void fetchPatientData(p.patient_id);
                    }}
                    className={`text-left p-4 rounded-xl border transition-colors ${
                      isSelected
                        ? 'bg-teal-50 border-teal-600 ring-1 ring-teal-600'
                        : 'bg-slate-50 border-slate-200 hover:border-slate-300'
                    }`}
                  >
                    <div className="flex items-center justify-between mb-1">
                      <span className="font-semibold text-slate-900 text-sm">{p.patient_name}</span>
                      {isSelected && <span className="w-2 h-2 rounded-full bg-emerald-600" />}
                    </div>
                    <div className="flex items-center justify-between text-xs text-slate-500">
                      <span>{p.relationship || 'Paired Dependent'}</span>
                      <span className="font-mono text-[11px]">{p.patient_id.slice(0, 8)}</span>
                    </div>
                  </button>
                );
              })}
            </div>
          ) : (
            <div className="p-4 bg-slate-50 border border-dashed border-slate-300 rounded-xl text-xs text-slate-600">
              No patients paired with <span className="font-semibold">{caregiverEmail}</span> yet. Enter the 6-character code generated on the patient&apos;s Health Monitor below.
            </div>
          )}

          {/* Claim 6-character PIN */}
          <div className="pt-3 border-t border-slate-200 flex flex-col sm:flex-row items-center gap-3">
            <div className="relative flex-1 w-full">
              <KeyRound className="w-4 h-4 text-teal-700 absolute left-3 top-3" />
              <input
                type="text"
                placeholder="Enter 6-character pairing code from Patient Health Monitor"
                value={pinInput}
                onChange={(e) => setPinInput(e.target.value.toUpperCase())}
                className="w-full pl-9 pr-4 py-2.5 bg-white border border-slate-300 rounded-xl text-slate-900 font-mono text-sm placeholder:text-slate-400 focus:border-teal-600 focus:outline-none"
              />
            </div>
            <button
              onClick={() => void handleClaimPin()}
              disabled={isClaimingPin || !pinInput.trim()}
              className="w-full sm:w-auto px-5 py-2.5 bg-teal-700 hover:bg-teal-800 text-white font-semibold rounded-xl text-sm disabled:opacity-50 shrink-0"
            >
              {isClaimingPin ? 'Pairing...' : 'Pair Patient'}
            </button>
          </div>
          {pinStatus && (
            <div className="text-xs text-teal-800 font-medium bg-teal-50 p-3 rounded-xl border border-teal-200">
              {pinStatus}
            </div>
          )}
        </div>

        {error && (
          <div className="p-4 bg-rose-50 text-rose-800 rounded-xl border border-rose-200 text-sm">
            {error}
          </div>
        )}

        {/* Selected Patient Monitoring View */}
        {loading && !dashboard && (
          <div className="bg-white border border-slate-200 rounded-2xl p-8 text-center text-sm text-slate-500">
            Loading patient telemetry...
          </div>
        )}

        {dashboard && (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
              <span>Live monitoring updated {lastUpdated ? lastUpdated.toLocaleTimeString() : 'just now'}</span>
              <span className="font-mono">Patient Ref: {selectedPatientId.slice(0, 8)}</span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <SafetyScoreCard
                status={
                  (dashboard.safety_status || 'MONITORING_UNAVAILABLE') as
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

            {/* Linkage 4: Optional Caregiver -> Emergency Escalation Controls */}
            <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-4">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-200 pb-4">
                <div className="flex items-start gap-3">
                  <div className="p-2.5 bg-rose-50 text-rose-700 rounded-xl border border-rose-200">
                    <Ambulance className="w-5 h-5" />
                  </div>
                  <div>
                    <h3 className="text-base font-bold text-slate-900">
                      Emergency Response & Escalation (Optional)
                    </h3>
                    <p className="text-xs text-slate-600 mt-0.5">
                      Control whether unacknowledged alerts auto-escalate, or dispatch emergency radar directly at this patient&apos;s GPS coordinates.
                    </p>
                  </div>
                </div>

                <label className="flex items-center gap-2.5 cursor-pointer bg-slate-50 border border-slate-200 px-3.5 py-2 rounded-xl shrink-0">
                  <input
                    type="checkbox"
                    checked={Boolean(dashboard.caregiver_emergency_enabled)}
                    disabled={updatingEmergencyToggle}
                    onChange={(e) => void handleToggleEmergencyEscalation(e.target.checked)}
                    className="w-4 h-4 rounded border-slate-300 text-rose-700 focus:ring-rose-600"
                  />
                  <span className="text-xs font-semibold text-slate-800">
                    Auto-Escalate Alerts ({dashboard.caregiver_emergency_enabled ? 'Enabled' : 'Off'})
                  </span>
                </label>
              </div>

              <div className="flex flex-wrap items-center gap-3">
                <button
                  onClick={handleEscalateEmergency}
                  disabled={triggeringEmergency}
                  className="px-4 py-2.5 bg-rose-700 hover:bg-rose-800 text-white rounded-xl text-xs font-semibold inline-flex items-center gap-2 disabled:opacity-50"
                >
                  <AlertTriangle className="w-4 h-4" />
                  {triggeringEmergency ? 'Escalating...' : 'Escalate to Emergency Radar'}
                </button>
                <a
                  href="tel:108"
                  className="px-4 py-2.5 bg-white border border-rose-300 text-rose-800 hover:bg-rose-50 rounded-xl text-xs font-semibold inline-flex items-center gap-1.5"
                >
                  <Phone className="w-3.5 h-3.5" /> Call 108 (Ambulance)
                </a>
                <a
                  href="tel:112"
                  className="px-4 py-2.5 bg-white border border-slate-300 text-slate-800 hover:bg-slate-50 rounded-xl text-xs font-semibold inline-flex items-center gap-1.5"
                >
                  <Phone className="w-3.5 h-3.5" /> Call 112 (Emergency)
                </a>
              </div>
            </div>

            {/* Live GPS Location + Map */}
            {dashboard.location && (
              <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-2.5">
                    <MapPin className="w-5 h-5 text-teal-700" />
                    <div>
                      <h3 className="font-bold text-slate-900 text-base">Live Patient Location</h3>
                      <p className="text-xs text-slate-500">
                        Lat {dashboard.location.latitude.toFixed(5)}, Lng {dashboard.location.longitude.toFixed(5)} (Accuracy ~{Math.round(dashboard.location.accuracy || 15)}m)
                      </p>
                    </div>
                  </div>
                  <a
                    href={`https://www.google.com/maps?q=${dashboard.location.latitude},${dashboard.location.longitude}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="px-3 py-1.5 bg-teal-700 hover:bg-teal-800 text-white text-xs font-semibold rounded-lg inline-flex items-center gap-1.5"
                  >
                    <MapPin className="w-3.5 h-3.5" /> Open in Maps
                  </a>
                </div>
                <CaregiverLocationMap
                  latitude={dashboard.location.latitude}
                  longitude={dashboard.location.longitude}
                />
              </div>
            )}

            {/* Recent Vitals */}
            <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm">
              <h3 className="font-bold mb-4 text-slate-900 text-base">Latest Health Readings</h3>
              {dashboard.vitals?.length ? (
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                  {dashboard.vitals.map((v: any, idx: number) => (
                    <div key={idx} className="p-4 bg-slate-50 rounded-xl border border-slate-200">
                      <div className="text-xs font-medium text-slate-500">
                        {v.vital_type || v.label || 'Reading'}
                      </div>
                      <div className="text-xl font-bold text-slate-900 mt-1">
                        {v.value !== null && v.value !== undefined ? `${v.value} ${v.unit || ''}` : 'No reading'}
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-slate-500">No recent readings recorded yet.</p>
              )}
            </div>

            {/* Health Alerts with Acknowledge Button */}
            <section className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm">
              <h3 className="font-bold mb-4 text-slate-900 text-base">Health Alerts</h3>
              {dashboard.events?.length ? (
                <div className="space-y-3">
                  {dashboard.events.map((event: any) => (
                    <article
                      key={event.id}
                      className="p-4 rounded-xl border border-slate-200 bg-slate-50 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
                    >
                      <div className="space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span
                            className={`text-xs rounded-full px-2 py-0.5 font-semibold border ${
                              event.severity === 'CRITICAL'
                                ? 'bg-rose-50 text-rose-700 border-rose-200'
                                : 'bg-amber-50 text-amber-800 border-amber-200'
                            }`}
                          >
                            {event.severity}
                          </span>
                          <span className="font-semibold text-sm text-slate-900">
                            {event.description || 'Health reading triggered an alert'}
                          </span>
                        </div>
                        <p className="text-xs text-slate-500">
                          {new Date(event.created_at).toLocaleString()} | Status:{' '}
                          <span className="font-semibold text-slate-700">
                            {event.status === 'RESOLVED' ? 'Acknowledged' : event.status}
                          </span>
                        </p>
                      </div>

                      {event.status !== 'RESOLVED' ? (
                        <button
                          onClick={() => void handleAcknowledgeAlert(event.id)}
                          disabled={acknowledgingId === event.id}
                          className="px-3.5 py-2 bg-teal-700 hover:bg-teal-800 text-white rounded-xl text-xs font-semibold inline-flex items-center gap-1.5 shrink-0 disabled:opacity-50"
                        >
                          <Check className="w-3.5 h-3.5" />
                          {acknowledgingId === event.id ? 'Acknowledging...' : 'Acknowledge Alert'}
                        </button>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-700 shrink-0">
                          <CheckCircle className="w-4 h-4" /> Acknowledged
                        </span>
                      )}
                    </article>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-slate-500">No recent alerts.</p>
              )}
            </section>
          </div>
        )}
      </div>
    </div>
  );
}
