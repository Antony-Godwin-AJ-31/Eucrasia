"use client";
import React, { useEffect, useState, useCallback } from 'react';
import { useRouter, useParams } from 'next/navigation';
import { PageTransition } from '@/components/motion/PageTransition';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { getVirtualConsultationRequest, cancelVirtualConsultationRequest, VCRequest } from '@/lib/api/virtualConsultations';
import { VideoCallOverlay } from '@/components/modules/VideoCallOverlay';
import { ConsultationChat } from '@/components/modules/ConsultationChat';

const STATUS_CONFIG: Record<string, { label: string; color: string; icon: string; description: string }> = {
  OPEN: { label: 'Awaiting Practitioner', color: 'text-amber-400', icon: 'WAITING', description: 'Your request has been submitted and is visible to eligible practitioners.' },
  ACCEPTED: { label: 'Practitioner Assigned', color: 'text-ga-400', icon: 'ASSIGNED', description: 'A practitioner has accepted your consultation request.' },
  IN_PROGRESS: { label: 'Consultation In Progress', color: 'text-blue-400', icon: 'LIVE', description: 'Your virtual consultation is currently in progress.' },
  COMPLETED: { label: 'Consultation Completed', color: 'text-green-400', icon: 'DONE', description: 'Your virtual consultation has been completed.' },
  CANCELLED: { label: 'Request Cancelled', color: 'text-red-400', icon: 'CANCELLED', description: 'This consultation request was cancelled.' },
};

export default function VirtualConsultationStatusPage() {
  const router = useRouter();
  const params = useParams();
  const locale = (params?.locale as string) || 'en';
  const requestId = params?.requestId as string;

  const [request, setRequest] = useState<VCRequest | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [cancelling, setCancelling] = useState(false);
  const [showVideoCall, setShowVideoCall] = useState(false);

  const fetchStatus = useCallback(async () => {
    if (!requestId) return;
    try {
      const data = await getVirtualConsultationRequest(requestId);
      setRequest(data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to load request status.');
    } finally {
      setLoading(false);
    }
  }, [requestId]);

  useEffect(() => {
    fetchStatus();
    // Poll every 8 seconds when status is still OPEN
    const interval = setInterval(() => {
      if (request?.status === 'OPEN' || request?.status === 'ACCEPTED' || request?.status === 'IN_PROGRESS') {
        fetchStatus();
      }
    }, 8000);
    return () => clearInterval(interval);
  }, [fetchStatus, request?.status]);

  const handleCancel = async () => {
    if (!requestId || !confirm('Are you sure you want to cancel this consultation request?')) return;
    setCancelling(true);
    try {
      await cancelVirtualConsultationRequest(requestId);
      await fetchStatus();
    } catch {
      alert('Failed to cancel request.');
    } finally {
      setCancelling(false);
    }
  };

  if (loading) {
    return (
      <div className="flex-1 w-full p-6 md:p-12 max-w-2xl mx-auto">
        <div className="bg-pb-900 border border-border-subtle rounded-3xl p-8 animate-pulse space-y-4">
          <div className="h-6 bg-pb-800 rounded w-1/2" />
          <div className="h-4 bg-pb-800 rounded w-3/4" />
          <div className="h-20 bg-pb-800 rounded" />
        </div>
      </div>
    );
  }

  if (error || !request) {
    return (
      <div className="flex-1 w-full p-6 md:p-12 max-w-2xl mx-auto">
        <div className="bg-pb-900 border border-red-500/30 rounded-3xl p-8 text-center space-y-4">
          <p className="text-white">{error || 'Request not found.'}</p>
          <Button variant="secondary" onClick={() => router.push(`/${locale}`)}>Return Home</Button>
        </div>
      </div>
    );
  }

  const statusInfo = STATUS_CONFIG[request.status] || STATUS_CONFIG.OPEN;

  return (
    <PageTransition>
      <div className="flex-1 w-full p-4 md:p-8 max-w-2xl mx-auto space-y-6">
        
        <div className="space-y-1">
          <h1 className="text-2xl font-bold text-white">Virtual Consultation</h1>
          <p className="text-text-muted text-sm">Request #{requestId.substring(0, 8).toUpperCase()}</p>
        </div>

        {/* Status Card */}
        <div className="bg-pb-900 border border-border-subtle rounded-3xl p-6 md:p-8 space-y-6">
          <div className="text-center space-y-3">
            <div className="text-6xl">{statusInfo.icon}</div>
            <h2 className={`text-xl font-bold ${statusInfo.color}`}>{statusInfo.label}</h2>
            <p className="text-text-secondary text-sm">{statusInfo.description}</p>
          </div>

          {/* Pulse animation when waiting */}
          {request.status === 'OPEN' && (
            <div className="flex items-center justify-center gap-2 text-text-muted text-xs">
              <span className="inline-block w-2 h-2 rounded-full bg-amber-400 animate-pulse" />
              Checking for available practitioners...
            </div>
          )}

          {/* Assigned Practitioner */}
          {request.assigned_practitioner_name && (
            <div className="bg-ga-400/10 border border-ga-400/30 rounded-xl p-4 space-y-2">
              <div className="text-xs font-bold text-ga-400 uppercase">Assigned Practitioner</div>
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-full bg-ga-400/20 flex items-center justify-center text-ga-400 font-bold text-lg">
                  {request.assigned_practitioner_name[0]}
                </div>
                <div>
                  <div className="text-white font-bold">{request.assigned_practitioner_name}</div>
                  <div className="text-text-muted text-xs">{request.requested_specialty}</div>
                </div>
              </div>
            </div>
          )}

          {/* Request Details */}
          <div className="grid grid-cols-2 gap-3">
            <div className="bg-[#070B22] p-3 rounded-xl">
              <div className="text-xs text-text-muted mb-1">Specialty</div>
              <div className="text-white text-sm font-medium">{request.requested_specialty}</div>
            </div>
            <div className="bg-[#070B22] p-3 rounded-xl">
              <div className="text-xs text-text-muted mb-1">Time Window</div>
              <div className="text-white text-sm font-medium capitalize">{request.preferred_time_window || 'Immediate'}</div>
            </div>
            <div className="bg-[#070B22] p-3 rounded-xl">
              <div className="text-xs text-text-muted mb-1">Urgency</div>
              <div className="text-white text-sm font-medium capitalize">{request.urgency_level}</div>
            </div>
            <div className="bg-[#070B22] p-3 rounded-xl">
              <div className="text-xs text-text-muted mb-1">Submitted</div>
              <div className="text-white text-sm font-medium">{new Date(request.created_at).toLocaleDateString()}</div>
            </div>
          </div>

          {/* Video Call and Chat Panels (if accepted or in progress) */}
          {(request.status === 'ACCEPTED' || request.status === 'IN_PROGRESS') && (
            <div className="space-y-6 pt-4 border-t border-border-subtle">
              <div className="bg-ga-400/10 border border-ga-400/30 rounded-2xl p-5 text-center space-y-3">
                <h3 className="text-white font-bold">Join Video Call</h3>
                <p className="text-text-secondary text-sm">Your practitioner is ready to see you.</p>
                <Button variant="primary" onClick={() => setShowVideoCall(true)} className="w-full">
                  Join Video Call
                </Button>
              </div>

              <div className="h-[400px]">
                <ConsultationChat 
                  roomId={requestId} 
                  senderType="patient" 
                  senderName="Patient" 
                />
              </div>
            </div>
          )}

          {/* Actions */}
          <div className="flex flex-wrap gap-3 justify-between pt-2 border-t border-border-subtle">
            <Button variant="secondary" onClick={() => router.push(`/${locale}`)}>← Return Home</Button>
            <div className="flex gap-3">
              {request.status === 'OPEN' && (
                <Button variant="ghost" onClick={handleCancel} disabled={cancelling} isLoading={cancelling}>
                  Cancel Request
                </Button>
              )}
              {(request.status === 'ACCEPTED' || request.status === 'IN_PROGRESS') && (
                <Button variant="ghost" onClick={() => router.push(`/${locale}/emergency`)}>
                  Emergency Help →
                </Button>
              )}
            </div>
          </div>
        </div>

        <p className="text-xs text-text-muted text-center">This page refreshes automatically every 8 seconds.</p>
      </div>
      
      {showVideoCall && (
        <VideoCallOverlay 
          roomId={requestId} 
          onClose={() => setShowVideoCall(false)} 
          userName="Patient" 
        />
      )}
    </PageTransition>
  );
}
