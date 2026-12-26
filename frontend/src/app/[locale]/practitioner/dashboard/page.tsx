'use client';
import React, { useEffect, useState } from 'react';
import { useTranslations } from 'next-intl';
import { useRouter, useParams } from 'next/navigation';
import Link from 'next/link';
import {
  Calendar,
  Video,
  Phone,
  AlertTriangle,
  Bell,
  Clock,
  XCircle,
  ShieldCheck,
  LogOut,
  ArrowRight,
  Stethoscope,
} from 'lucide-react';
import { withAuth } from '@/lib/auth/withAuth';
import { useAuth } from '@/lib/auth/useAuth';
import { Button } from '@/components/ui/Button';
import { getCases } from '@/lib/api/cases';
import { logout } from '@/lib/api/auth';
import { listOpenVCRequests } from '@/lib/api/virtualConsultations';
import { updateOnlineStatus, getMyBookings, BookingResponse } from '@/lib/api/bookings';

function PractitionerDashboardPage() {
  const t = useTranslations('practitioner');
  const { practitioner, clearAuth } = useAuth();
  const router = useRouter();
  const params = useParams();
  const locale = (params?.locale as string) || 'en';

  const [loading, setLoading] = useState(true);
  const [urgentCases, setUrgentCases] = useState<any[]>([]);
  const [activeCases, setActiveCases] = useState<any[]>([]);
  const [myBookings, setMyBookings] = useState<BookingResponse[]>([]);
  const [onlineStatus, setOnlineStatus] = useState<string>('offline');
  const [statusUpdating, setStatusUpdating] = useState(false);
  const [stats, setStats] = useState({
    pendingReview: 0,
    underReview: 0,
    urgentFlags: 0,
    completedToday: 0,
    openVirtualRequests: 0,
  });

  const prevVCRequestsCount = React.useRef(0);

  useEffect(() => {
    let isMounted = true;
    const fetchDashboardData = async () => {
      try {
        const [casesRes, vcRes, bookingsRes] = await Promise.allSettled([
          getCases(),
          listOpenVCRequests(),
          getMyBookings(),
        ]);

        const rawCases = casesRes.status === 'fulfilled' ? casesRes.value : [];
        const cases: any[] = Array.isArray(rawCases) ? rawCases : rawCases?.items || [];
        const urgent = cases.filter((c: any) => c.urgency === 'EMERGENCY' || c.urgency === 'HIGH');
        const active = cases.filter(
          (c: any) => c.case_status === 'NEW' || c.case_status === 'UNDER_REVIEW'
        );

        const virtualRequests: any[] = vcRes.status === 'fulfilled' ? vcRes.value : [];
        if (
          isMounted &&
          virtualRequests.length > prevVCRequestsCount.current &&
          typeof Notification !== 'undefined' &&
          Notification.permission === 'granted'
        ) {
          new Notification('New Virtual Consultation Request', {
            body: `A new ${practitioner?.specialty || 'consultation'} request is available.`,
          });
        }
        if (isMounted) prevVCRequestsCount.current = virtualRequests.length;

        if (!isMounted) return;

        setUrgentCases(urgent);
        setActiveCases(active);

        if (bookingsRes.status === 'fulfilled' && isMounted) {
          setMyBookings(bookingsRes.value);
        }

        const today = new Date().toISOString().split('T')[0];
        setStats({
          pendingReview: cases.filter((c: any) => c.case_status === 'NEW').length,
          underReview: cases.filter((c: any) => c.case_status === 'UNDER_REVIEW').length,
          urgentFlags: urgent.length,
          completedToday: cases.filter(
            (c: any) => c.case_status === 'COMPLETED' && c.updated_at?.startsWith(today)
          ).length,
          openVirtualRequests: virtualRequests.length,
        });
      } catch (err) {
        console.error('Failed to fetch dashboard data', err);
      } finally {
        if (isMounted) setLoading(false);
      }
    };

    fetchDashboardData();
    const interval = setInterval(() => {
      if (document.visibilityState === 'visible') void fetchDashboardData();
    }, 30000);

    return () => {
      isMounted = false;
      clearInterval(interval);
    };
  }, [practitioner]);

  const requestNotificationPermission = async () => {
    if ('Notification' in window) {
      const permission = await Notification.requestPermission();
      if (permission === 'granted') {
        alert('Notifications enabled. You will be alerted for new consultation requests.');
      }
    }
  };

  const handleLogout = async () => {
    try {
      await updateOnlineStatus('offline');
      await logout();
    } catch {}
    clearAuth();
    router.push(`/${locale}/practitioner/login`);
  };

  const handleStatusChange = async (newStatus: string) => {
    setStatusUpdating(true);
    try {
      await updateOnlineStatus(newStatus);
      setOnlineStatus(newStatus);
    } catch {
      alert('Failed to update online status');
    } finally {
      setStatusUpdating(false);
    }
  };

  const CaseCard = ({ caseItem, isUrgent }: { caseItem: any; isUrgent?: boolean }) => (
    <Link
      href={`/${locale}/practitioner/cases/${caseItem.id}`}
      className="min-w-[300px] flex-shrink-0 bg-white border border-slate-200 hover:border-teal-400 rounded-2xl p-5 shadow-sm transition-colors cursor-pointer"
    >
      <div className="flex justify-between items-start mb-3">
        <span className="text-xs text-slate-500 font-mono">
          {String(caseItem.id).substring(0, 8)}
        </span>
        <span className="text-xs text-slate-500">
          {new Date(caseItem.created_at).toLocaleDateString()}
        </span>
      </div>
      <h4 className="text-slate-900 font-semibold mb-3 line-clamp-2 text-sm">
        {caseItem.primary_concern || 'Patient Clinical Assessment'}
      </h4>
      <div className="flex flex-wrap gap-2">
        {isUrgent && (
          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-rose-50 text-rose-700 border border-rose-200">
            <AlertTriangle className="w-3 h-3" /> {caseItem.urgency}
          </span>
        )}
        <span
          className={`px-2.5 py-0.5 rounded-full text-xs font-semibold border ${
            caseItem.case_status === 'NEW'
              ? 'bg-teal-50 text-teal-800 border-teal-200'
              : 'bg-slate-100 text-slate-700 border-slate-200'
          }`}
        >
          {caseItem.case_status}
        </span>
        {caseItem.assigned_practitioner_id ? (
          <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-50 text-blue-700 border border-blue-200">
            Claimed
          </span>
        ) : (
          <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-50 text-amber-800 border border-amber-200">
            Unclaimed
          </span>
        )}
      </div>
    </Link>
  );

  const verificationStatus = (practitioner as any)?.verification_status;

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 pb-20">
      <div className="max-w-7xl mx-auto p-6 md:p-10 space-y-8">
        {/* Verification Banner */}
        {practitioner && verificationStatus !== 'verified' && (
          <div
            className={`rounded-2xl border p-4 flex items-center justify-between gap-4 ${
              verificationStatus === 'under_review'
                ? 'bg-amber-50 border-amber-200'
                : verificationStatus === 'rejected'
                  ? 'bg-rose-50 border-rose-200'
                  : 'bg-blue-50 border-blue-200'
            }`}
          >
            <div className="flex items-center gap-3">
              {verificationStatus === 'under_review' ? (
                <Clock className="w-5 h-5 text-amber-700 shrink-0" />
              ) : verificationStatus === 'rejected' ? (
                <XCircle className="w-5 h-5 text-rose-700 shrink-0" />
              ) : (
                <AlertTriangle className="w-5 h-5 text-blue-700 shrink-0" />
              )}
              <div>
                <p className="text-slate-900 font-semibold text-sm">
                  {verificationStatus === 'under_review'
                    ? 'Verification Under Review'
                    : verificationStatus === 'rejected'
                      ? 'Verification Rejected'
                      : 'Complete Your Verification'}
                </p>
                <p className="text-slate-600 text-xs mt-0.5">
                  {verificationStatus === 'under_review'
                    ? 'Your documents are being reviewed. Patients will see your verification as pending.'
                    : verificationStatus === 'rejected'
                      ? 'Please re-submit your medical registration credentials.'
                      : 'Complete your identity and credential verification to appear in patient searches.'}
                </p>
              </div>
            </div>
            {!(practitioner as any).onboarding_complete && (
              <Link href={`/${locale}/practitioner/register`}>
                <Button size="sm" variant="primary">
                  Complete Setup
                </Button>
              </Link>
            )}
          </div>
        )}

        {verificationStatus === 'verified' && (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3.5 flex items-center gap-2.5 text-emerald-800 text-sm font-medium">
            <ShieldCheck className="w-5 h-5 text-emerald-700 shrink-0" />
            <span>Verified Practitioner - Visible in live patient directory</span>
          </div>
        )}

        {/* Header */}
        <header className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-col md:flex-row justify-between items-start md:items-center gap-5">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-teal-700 mb-1">
              Clinician Portal
            </p>
            <h1 className="text-2xl md:text-3xl font-bold text-slate-900">
              {t('dashboard_title') || 'Practitioner Dashboard'}
            </h1>
            <div className="flex items-center gap-2.5 mt-1">
              <span className="text-sm text-slate-600">
                {t('dashboard_welcome') || 'Welcome'}, {practitioner?.name || 'Clinician'}
              </span>
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-teal-50 text-teal-800 border border-teal-200">
                {practitioner?.role || 'PRACTITIONER'}
              </span>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <div className="flex bg-slate-100 border border-slate-200 p-1 rounded-xl">
              {[
                { key: 'online', label: 'Online', dot: 'bg-emerald-500' },
                { key: 'busy', label: 'Busy', dot: 'bg-amber-500' },
                { key: 'offline', label: 'Offline', dot: 'bg-slate-400' },
              ].map((st) => (
                <button
                  key={st.key}
                  disabled={statusUpdating}
                  onClick={() => handleStatusChange(st.key)}
                  className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
                    onlineStatus === st.key
                      ? 'bg-white text-slate-900 shadow-sm'
                      : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  <span className={`w-2 h-2 rounded-full ${st.dot}`} />
                  {st.label}
                </button>
              ))}
            </div>
            <button
              onClick={requestNotificationPermission}
              className="inline-flex items-center gap-1.5 px-3 py-2 bg-white border border-slate-300 rounded-xl text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <Bell className="w-3.5 h-3.5" /> Alerts
            </button>
            <button
              onClick={handleLogout}
              className="inline-flex items-center gap-1.5 px-3 py-2 bg-white border border-slate-300 rounded-xl text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <LogOut className="w-3.5 h-3.5" /> Logout
            </button>
          </div>
        </header>

        {/* Stats Strip */}
        <section className="grid grid-cols-2 md:grid-cols-5 gap-4">
          {[
            { label: 'Pending Review', value: stats.pendingReview, color: 'text-slate-900' },
            { label: 'Under Review', value: stats.underReview, color: 'text-blue-700' },
            { label: 'Virtual Requests', value: stats.openVirtualRequests, color: 'text-teal-700' },
            { label: 'Urgent Flags', value: stats.urgentFlags, color: 'text-rose-700' },
            { label: 'Completed Today', value: stats.completedToday, color: 'text-emerald-700' },
          ].map((stat) => (
            <div key={stat.label} className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
              <h3 className="text-slate-500 text-xs uppercase tracking-wider font-semibold mb-1.5">
                {stat.label}
              </h3>
              <p className={`text-3xl font-bold ${stat.color}`}>{loading ? '-' : stat.value}</p>
            </div>
          ))}
        </section>

        {/* Upcoming Bookings */}
        <section className="space-y-3">
          <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
            <Calendar className="w-5 h-5 text-teal-700" /> Scheduled Bookings
          </h2>
          <div className="flex overflow-x-auto pb-2 gap-4">
            {myBookings.length > 0 ? (
              myBookings.map((b) => (
                <Link
                  href={`/${locale}/virtual-consultation/booking/${b.id}`}
                  className="min-w-[290px] flex-shrink-0 bg-white border border-slate-200 hover:border-teal-400 rounded-2xl p-5 shadow-sm transition-colors"
                  key={b.id}
                >
                  <div className="flex justify-between items-start mb-2">
                    <span className="text-xs text-slate-500">
                      {b.scheduled_time ? new Date(b.scheduled_time).toLocaleString() : 'Immediate'}
                    </span>
                    <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-teal-50 text-teal-800 border border-teal-200">
                      {b.status}
                    </span>
                  </div>
                  <h4 className="text-slate-900 font-semibold mb-1 text-sm">{b.patient_name}</h4>
                  <div className="text-xs text-slate-600 flex items-center gap-1.5">
                    {b.consultation_mode.includes('Video') ? (
                      <Video className="w-3.5 h-3.5 text-teal-700" />
                    ) : (
                      <Phone className="w-3.5 h-3.5 text-teal-700" />
                    )}
                    {b.consultation_mode}
                  </div>
                </Link>
              ))
            ) : (
              <div className="w-full bg-white border border-dashed border-slate-300 rounded-2xl p-6 text-center text-sm text-slate-500">
                No scheduled bookings right now.
              </div>
            )}
          </div>
        </section>

        {/* Urgent Cases */}
        <section className="space-y-3">
          <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
            <AlertTriangle className="w-5 h-5 text-rose-600" /> Urgent & Safety-Flagged Cases
          </h2>
          <div className="flex overflow-x-auto pb-2 gap-4">
            {urgentCases.length > 0 ? (
              urgentCases.map((c) => <CaseCard key={c.id} caseItem={c} isUrgent />)
            ) : (
              <div className="w-full bg-white border border-dashed border-slate-300 rounded-2xl p-6 text-center text-sm text-slate-500">
                No urgent cases in the opted-in queue.
              </div>
            )}
          </div>
        </section>

        {/* Active Cases */}
        <section className="space-y-3">
          <div className="flex justify-between items-center">
            <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
              <Stethoscope className="w-5 h-5 text-teal-700" /> Opted-In Assessment Queue
            </h2>
            <Link
              href={`/${locale}/practitioner/cases`}
              className="text-xs font-semibold text-teal-700 hover:text-teal-900 inline-flex items-center gap-1"
            >
              View All Cases <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          <div className="flex overflow-x-auto pb-2 gap-4">
            {activeCases.length > 0 ? (
              activeCases.map((c) => <CaseCard key={c.id} caseItem={c} />)
            ) : (
              <div className="w-full bg-white border border-dashed border-slate-300 rounded-2xl p-6 text-center text-sm text-slate-500">
                No pending assessments shared for review.
              </div>
            )}
          </div>
        </section>

        {/* Quick Actions */}
        <section className="bg-white border border-slate-200 rounded-2xl p-6 flex flex-col md:flex-row items-start md:items-center justify-between gap-4 shadow-sm">
          <div>
            <h2 className="text-lg font-bold text-slate-900">Clinical Operations</h2>
            <p className="text-slate-600 text-sm">
              Claim shared assessments, write clinical impressions, or issue optional prescriptions for pharmacy delivery.
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <Link href={`/${locale}/practitioner/virtual-requests`}>
              <Button variant="secondary">Virtual Requests</Button>
            </Link>
            <Link href={`/${locale}/practitioner/cases`}>
              <Button variant="primary">{t('view_all_cases') || 'Open Case Queue'}</Button>
            </Link>
          </div>
        </section>
      </div>
    </div>
  );
}

export default withAuth(PractitionerDashboardPage);
