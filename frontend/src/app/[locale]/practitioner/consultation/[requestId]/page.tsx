'use client';
import React, { useEffect, useState } from 'react';
import { useRouter, useParams } from 'next/navigation';
import {
  ArrowLeft,
  ArrowRight,
  Video,
  CheckCircle2,
  FileText,
  Sparkles,
} from 'lucide-react';
import { withAuth } from '@/lib/auth/withAuth';
import { Button } from '@/components/ui/Button';
import {
  getVirtualConsultationRequest,
  updateVCRequestStatus,
  VCRequest,
} from '@/lib/api/virtualConsultations';
import { getConsultationDetails } from '@/lib/api/consultations';
import { VideoCallOverlay } from '@/components/modules/VideoCallOverlay';
import { ConsultationChat } from '@/components/modules/ConsultationChat';
import { useAuth } from '@/lib/auth/useAuth';

function ActiveConsultationPage() {
  const router = useRouter();
  const params = useParams();
  const locale = (params?.locale as string) || 'en';
  const requestId = params?.requestId as string;

  const [vcRequest, setVcRequest] = useState<VCRequest | null>(null);
  const [consultationData, setConsultationData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [updating, setUpdating] = useState(false);
  const [practitionerNotes, setPractitionerNotes] = useState('');
  const [showVideoCall, setShowVideoCall] = useState(false);
  const { practitioner } = useAuth();

  useEffect(() => {
    const load = async () => {
      if (!requestId) return;
      try {
        const req = await getVirtualConsultationRequest(requestId);
        setVcRequest(req);
        if (req.consultation_id) {
          try {
            const details = await getConsultationDetails(req.consultation_id);
            setConsultationData(details);
          } catch {}
        }
      } catch (err) {
        console.error('Failed to load consultation request', err);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [requestId]);

  const handleStatusUpdate = async (status: string) => {
    if (!requestId) return;
    setUpdating(true);
    try {
      const updated = await updateVCRequestStatus(requestId, status);
      setVcRequest(updated);
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Failed to update status.');
    } finally {
      setUpdating(false);
    }
  };

  let aiData: any = null;
  if (vcRequest?.assessment_summary) {
    try {
      aiData = JSON.parse(vcRequest.assessment_summary);
    } catch {}
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50 p-6 md:p-10">
        <div className="max-w-4xl mx-auto space-y-4">
          {[1, 2, 3].map((i) => (
            <div key={i} className="bg-white border border-slate-200 rounded-2xl h-32 animate-pulse" />
          ))}
        </div>
      </div>
    );
  }

  if (!vcRequest) {
    return (
      <div className="min-h-screen bg-slate-50 p-6 md:p-12">
        <div className="max-w-xl mx-auto bg-white border border-rose-200 rounded-2xl p-8 text-center space-y-4">
          <p className="text-slate-900 font-semibold">Consultation request not found.</p>
          <Button
            variant="secondary"
            onClick={() => router.push(`/${locale}/practitioner/virtual-requests`)}
          >
            Back to Requests
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 pb-20">
      <div className="max-w-4xl mx-auto p-4 md:p-8 space-y-6">
        {/* Header */}
        <div className="bg-white border border-slate-200 rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4 shadow-sm">
          <div>
            <button
              onClick={() => router.push(`/${locale}/practitioner/virtual-requests`)}
              className="inline-flex items-center gap-1.5 text-slate-500 hover:text-slate-800 text-xs font-semibold mb-1.5"
            >
              <ArrowLeft className="w-3.5 h-3.5" /> All Virtual Requests
            </button>
            <h1 className="text-2xl font-bold text-slate-900">Active Virtual Consultation</h1>
            <p className="text-slate-500 text-xs font-mono mt-0.5">
              #{requestId.substring(0, 8).toUpperCase()} | {vcRequest.requested_specialty}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            {vcRequest.consultation_id && (
              <button
                onClick={() =>
                  router.push(`/${locale}/practitioner/cases/${vcRequest.consultation_id}`)
                }
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-teal-700 hover:bg-teal-800 text-white text-xs font-semibold"
              >
                <FileText className="w-3.5 h-3.5" /> Open Full Case & Prescribe
              </button>
            )}
            <span className="px-3 py-1.5 rounded-xl border border-teal-200 bg-teal-50 text-teal-800 text-xs font-bold">
              {vcRequest.status.replace('_', ' ')}
            </span>
          </div>
        </div>

        {/* Status Controls */}
        {(vcRequest.status === 'ACCEPTED' || vcRequest.status === 'IN_PROGRESS') && (
          <div className="bg-white border border-slate-200 rounded-2xl p-4 flex flex-wrap gap-3 items-center justify-between shadow-sm">
            <span className="text-slate-600 text-sm">Consultation progression:</span>
            <div className="flex gap-3">
              {vcRequest.status === 'ACCEPTED' && (
                <Button
                  variant="primary"
                  size="sm"
                  onClick={() => handleStatusUpdate('IN_PROGRESS')}
                  disabled={updating}
                  isLoading={updating}
                >
                  Start Consultation
                </Button>
              )}
              {vcRequest.status === 'IN_PROGRESS' && (
                <Button
                  variant="primary"
                  size="sm"
                  onClick={() => handleStatusUpdate('COMPLETED')}
                  disabled={updating}
                  isLoading={updating}
                >
                  Complete Consultation
                </Button>
              )}
            </div>
          </div>
        )}

        {/* AI Summary */}
        {aiData && (
          <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4 shadow-sm">
            <div className="flex items-center justify-between border-b border-slate-200 pb-3">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-teal-700" />
                <h2 className="text-base font-bold text-slate-900">AI Triage Summary</h2>
              </div>
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-50 text-amber-800 border border-amber-200">
                Preliminary Triage
              </span>
            </div>

            {aiData.summary && (
              <div className="bg-slate-50 border border-slate-200 p-4 rounded-xl">
                <div className="text-xs font-bold text-slate-500 uppercase mb-1">Summary</div>
                <p className="text-slate-800 text-sm leading-relaxed">{aiData.summary}</p>
              </div>
            )}

            {aiData.possible_concerns?.length > 0 && (
              <div className="space-y-2">
                <div className="text-xs font-bold text-slate-500 uppercase">Possible Concerns</div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {aiData.possible_concerns.map((c: string, i: number) => (
                    <div
                      key={i}
                      className="bg-slate-50 border border-slate-200 p-3 rounded-xl text-slate-800 text-sm"
                    >
                      {c}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Video Call & Chat */}
        {(vcRequest.status === 'ACCEPTED' || vcRequest.status === 'IN_PROGRESS') && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="bg-white border border-slate-200 rounded-2xl p-6 flex flex-col items-center justify-center space-y-4 text-center shadow-sm">
              <div className="w-12 h-12 rounded-full bg-teal-50 text-teal-700 flex items-center justify-center">
                <Video className="w-6 h-6" />
              </div>
              <h3 className="text-slate-900 font-bold text-lg">Live Video Room</h3>
              <p className="text-slate-600 text-sm">
                Launch the encrypted WebRTC consultation room with the patient.
              </p>
              <Button
                variant="primary"
                onClick={() => setShowVideoCall(true)}
                className="w-full max-w-xs"
              >
                Start Video Call
              </Button>
            </div>

            <div className="h-[400px]">
              <ConsultationChat
                roomId={requestId}
                senderType="practitioner"
                senderName={`Dr. ${practitioner?.name || 'Practitioner'}`}
              />
            </div>
          </div>
        )}

        {/* Consultation Details & Notes */}
        <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4 shadow-sm">
          <h2 className="text-base font-bold text-slate-900 border-b border-slate-200 pb-3">
            Consultation Details
          </h2>
          <div className="grid grid-cols-2 gap-3 text-sm">
            <div className="bg-slate-50 border border-slate-200 p-3 rounded-xl">
              <div className="text-xs text-slate-500">Specialty</div>
              <div className="text-slate-900 font-semibold">{vcRequest.requested_specialty}</div>
            </div>
            <div className="bg-slate-50 border border-slate-200 p-3 rounded-xl">
              <div className="text-xs text-slate-500">Urgency</div>
              <div className="text-slate-900 font-semibold capitalize">{vcRequest.urgency_level}</div>
            </div>
          </div>

          {consultationData?.intake_response?.reason && (
            <div className="bg-slate-50 border border-slate-200 p-3 rounded-xl text-sm">
              <div className="text-xs text-slate-500 mb-1">Linked Assessment Complaint</div>
              <div className="text-slate-900">{consultationData.intake_response.reason}</div>
            </div>
          )}

          <div className="space-y-2 pt-2">
            <label className="block text-xs font-semibold uppercase text-slate-600">
              Session Scratchpad
            </label>
            <textarea
              className="w-full bg-white border border-slate-300 p-3.5 rounded-xl text-slate-900 text-sm focus:border-teal-600 focus:outline-none h-28 resize-none"
              placeholder="Document quick observations here..."
              value={practitionerNotes}
              onChange={(e) => setPractitionerNotes(e.target.value)}
            />
            <div className="flex justify-end">
              <button
                onClick={() =>
                  router.push(
                    vcRequest.consultation_id
                      ? `/${locale}/practitioner/cases/${vcRequest.consultation_id}`
                      : `/${locale}/practitioner/cases`
                  )
                }
                className="inline-flex items-center gap-1.5 text-xs font-semibold text-teal-700 hover:text-teal-900"
              >
                Open Case Record to Save Assessment or Issue Prescription <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        </div>

        {vcRequest.status === 'COMPLETED' && (
          <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-6 text-center space-y-3">
            <CheckCircle2 className="w-10 h-10 text-emerald-700 mx-auto" />
            <p className="text-emerald-900 font-bold">Consultation Completed</p>
            <Button
              variant="secondary"
              onClick={() => router.push(`/${locale}/practitioner/dashboard`)}
            >
              Back to Dashboard
            </Button>
          </div>
        )}
      </div>

      {showVideoCall && (
        <VideoCallOverlay
          roomId={requestId}
          onClose={() => setShowVideoCall(false)}
          userName={`Dr. ${practitioner?.name || 'Practitioner'}`}
        />
      )}
    </div>
  );
}

export default withAuth(ActiveConsultationPage);
