"use client";
import React, { useEffect, useState, useCallback } from 'react';
import { useRouter, useParams } from 'next/navigation';
import { withAuth } from '@/lib/auth/withAuth';
import { useAuth } from '@/lib/auth/useAuth';
import { PageTransition } from '@/components/motion/PageTransition';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { listOpenVCRequests, claimVCRequest, VCRequest } from '@/lib/api/virtualConsultations';
import Link from 'next/link';

const URGENCY_COLORS: Record<string, string> = {
  routine: 'text-green-400 border-green-500/30 bg-green-500/10',
  soon: 'text-amber-400 border-amber-500/30 bg-amber-500/10',
  urgent: 'text-orange-400 border-orange-500/30 bg-orange-500/10',
  emergency: 'text-red-400 border-red-500/30 bg-red-500/10',
};

const TIME_ICONS: Record<string, string> = {
  immediate: 'ASAP',
  morning: 'AM',
  afternoon: 'PM',
  evening: 'EVE',
};

function VirtualRequestsPage() {
  const router = useRouter();
  const params = useParams();
  const locale = (params?.locale as string) || 'en';
  const { practitioner } = useAuth();

  const [requests, setRequests] = useState<VCRequest[]>([]);
  const [loading, setLoading] = useState(true);
  const [claiming, setClaiming] = useState<string | null>(null);
  const [claimError, setClaimError] = useState<string | null>(null);
  const [claimSuccess, setClaimSuccess] = useState<string | null>(null);

  // Verification gate - only verified practitioners can see patient requests
  const verificationStatus = (practitioner as any)?.verification_status;
  if (practitioner && verificationStatus !== 'verified') {
    return (
      <PageTransition>
        <div className="flex-1 w-full flex items-center justify-center min-h-[70vh] p-6">
          <div className="max-w-md w-full text-center space-y-6">
            <div className="w-20 h-20 bg-amber-500/20 rounded-full flex items-center justify-center mx-auto">
              <svg className="w-10 h-10 text-amber-400" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" /></svg>
            </div>
            <div>
              <h2 className="text-2xl font-bold text-white mb-2">Verification Required</h2>
              <p className="text-text-secondary text-sm leading-relaxed">
                {verificationStatus === 'under_review'
                  ? 'Your identity verification is currently under review. You will gain access to patient consultation requests once your credentials are approved.'
                  : verificationStatus === 'rejected'
                  ? 'Your verification was not approved. Please re-submit your credentials to access patient requests.'
                  : 'To protect patient safety, you must complete identity and credential verification before accessing patient consultation requests.'}
              </p>
            </div>
            <div className="p-4 rounded-xl bg-pb-800 border border-border-subtle text-left space-y-3">
              <p className="text-sm font-semibold text-white">What you need to complete:</p>
              <div className="space-y-2 text-sm text-text-secondary">
                <div className="flex items-center gap-2"><span className="text-ga-400">[OK]</span> MCI / NMC Registration Number</div>
                <div className="flex items-center gap-2"><span className="text-ga-400">[OK]</span> Aadhaar Number for identity proof</div>
                <div className="flex items-center gap-2"><span className="text-ga-400">[OK]</span> Medical degree and specialty details</div>
              </div>
            </div>
            {verificationStatus !== 'under_review' && (
              <Link href={`/${locale}/practitioner/register`}>
                <Button size="lg" className="w-full">Complete Verification →</Button>
              </Link>
            )}
            <Link href={`/${locale}/practitioner/dashboard`}>
              <Button variant="ghost" size="sm" className="w-full">Back to Dashboard</Button>
            </Link>
          </div>
        </div>
      </PageTransition>
    );
  }


  const fetchRequests = useCallback(async () => {
    try {
      const data = await listOpenVCRequests();
      setRequests(data);
    } catch {
      // Silently handle if no requests
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchRequests();
    const interval = setInterval(fetchRequests, 10000);
    return () => clearInterval(interval);
  }, [fetchRequests]);

  const handleClaim = async (requestId: string) => {
    setClaiming(requestId);
    setClaimError(null);
    setClaimSuccess(null);
    try {
      await claimVCRequest(requestId);
      setClaimSuccess(requestId);
      // Remove from list and redirect to active consultation
      setRequests(prev => prev.filter(r => r.id !== requestId));
      setTimeout(() => {
        router.push(`/${locale}/practitioner/consultation/${requestId}`);
      }, 1000);
    } catch (err: any) {
      const msg = err?.response?.data?.detail || 'Failed to accept consultation.';
      setClaimError(msg);
      // Refresh list to show updated state
      await fetchRequests();
    } finally {
      setClaiming(null);
    }
  };

  return (
    <PageTransition>
      <div className="flex-1 w-full p-4 md:p-8 max-w-5xl mx-auto space-y-6">
        
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2 text-text-muted text-sm cursor-pointer mb-1" onClick={() => router.push(`/${locale}/practitioner/dashboard`)}>
              <span>←</span><span>Dashboard</span>
            </div>
            <h1 className="text-2xl font-bold text-white">Open Consultation Requests</h1>
            <p className="text-text-secondary text-sm">Requests matching your specialty · Auto-refreshes every 10s</p>
          </div>
          <div className="flex flex-col items-end gap-2">
            <Button variant="secondary" size="sm" onClick={async () => {
              if ('Notification' in window) {
                const p = await Notification.requestPermission();
                if (p === 'granted') alert('Notifications enabled!');
              }
            }}>
              Enable Notifications
            </Button>
            <div className="bg-pb-900 border border-border-subtle px-4 py-2 rounded-xl text-center flex gap-3 items-center">
              <div className="text-ga-400 font-bold text-xl">{requests.length}</div>
              <div className="text-text-muted text-xs">Open</div>
            </div>
          </div>
        </div>

        {/* Specialty filter info */}
        {practitioner?.specialty && (
          <div className="bg-ga-400/10 border border-ga-400/20 rounded-xl p-3 flex items-center gap-2">
            <span className="text-ga-400 font-bold text-xs">FILTER:</span>
            <span className="text-text-secondary text-sm">Showing requests for: <strong className="text-white">{practitioner.specialty}</strong> and General Medicine</span>
          </div>
        )}

        {claimError && (
          <div className="bg-red-900/30 border border-red-500/40 rounded-xl p-3 text-red-300 text-sm">
            {claimError}
          </div>
        )}

        {claimSuccess && (
          <div className="bg-ga-400/20 border border-ga-400/40 rounded-xl p-3 text-ga-400 text-sm">
            Consultation accepted. Redirecting to active session...
          </div>
        )}

        {/* Requests List */}
        {loading ? (
          <div className="space-y-4">
            {[1,2,3].map(i => (
              <div key={i} className="bg-pb-900 border border-border-subtle rounded-2xl p-5 animate-pulse space-y-3">
                <div className="h-4 bg-pb-800 rounded w-1/3" />
                <div className="h-3 bg-pb-800 rounded w-2/3" />
              </div>
            ))}
          </div>
        ) : requests.length === 0 ? (
          <div className="bg-pb-900 border border-border-subtle rounded-3xl p-12 text-center space-y-4">
            <h3 className="text-white font-bold text-lg">No Open Requests</h3>
            <p className="text-text-secondary text-sm">There are no open consultation requests matching your specialty at this time. Check back soon.</p>
            <Button variant="secondary" onClick={fetchRequests}>Refresh</Button>
          </div>
        ) : (
          <div className="space-y-4">
            {requests.map((req) => {
              let summaryText = '';
              try {
                const parsed = req.assessment_summary ? JSON.parse(req.assessment_summary) : null;
                summaryText = parsed?.summary || '';
              } catch { summaryText = ''; }
              
              const urgencyClass = URGENCY_COLORS[req.urgency_level] || URGENCY_COLORS.routine;
              const timeIcon = TIME_ICONS[req.preferred_time_window || 'immediate'] || 'TIME';
              const isClaiming = claiming === req.id;

              return (
                <div key={req.id} className="bg-pb-900 border border-border-subtle rounded-2xl p-5 space-y-4 hover:border-ga-400/30 transition-colors">
                  <div className="flex items-start justify-between gap-4">
                    <div className="space-y-1">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="text-white font-bold">{req.requested_specialty}</span>
                        {req.ai_recommended_specialty && req.ai_recommended_specialty !== req.requested_specialty && (
                          <span className="text-xs text-ga-400">AI: {req.ai_recommended_specialty}</span>
                        )}
                      </div>
                      <div className="text-text-muted text-xs">
                        Request #{req.id.substring(0, 8).toUpperCase()} · {new Date(req.created_at).toLocaleDateString()} {new Date(req.created_at).toLocaleTimeString()}
                      </div>
                    </div>
                    <div className={`px-3 py-1 rounded-full border text-xs font-bold capitalize ${urgencyClass}`}>
                      {req.urgency_level}
                    </div>
                  </div>

                  {summaryText && (
                    <div className="bg-[#070B22] p-3 rounded-xl text-sm text-text-secondary line-clamp-2">
                      {summaryText}
                    </div>
                  )}

                  <div className="flex items-center gap-4 text-xs text-text-muted">
                    <span>{timeIcon} {req.preferred_time_window ? req.preferred_time_window.charAt(0).toUpperCase() + req.preferred_time_window.slice(1) : 'Immediate'}</span>
                    {req.preferred_date && <span>Date: {req.preferred_date}</span>}
                  </div>

                  <div className="flex justify-end">
                    <Button
                      variant="primary"
                      size="sm"
                      onClick={() => handleClaim(req.id)}
                      disabled={isClaiming || !!claiming}
                      isLoading={isClaiming}
                    >
                      {isClaiming ? 'Accepting...' : 'Accept Consultation →'}
                    </Button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </PageTransition>
  );
}

export default withAuth(VirtualRequestsPage);
