'use client';

import React, { useEffect, useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import {
  AlertTriangle,
  Phone,
  Download,
  Trash2,
  ClipboardList,
  Paperclip,
  Stethoscope,
  Pill,
  Ambulance,
  Home,
  ShieldCheck,
  CheckCircle2,
  ArrowRight,
  Lock,
} from 'lucide-react';
import {
  getConsultationDetails,
  deleteConsultation,
  exportData,
  triggerAssessment,
  setReviewPreference,
} from '@/lib/api/consultations';
import { Button } from '@/components/ui/Button';
import { useIntakeStore } from '@/stores/intakeStore';

export default function AssessmentResultPage() {
  const params = useParams();
  const id = (params?.id as string) || '';
  const locale = (params?.locale as string) || 'en';
  const router = useRouter();
  const aiResult = useIntakeStore((state) => state.aiResult);
  const setAiResult = useIntakeStore((state) => state.setAiResult);

  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [isRefining, setIsRefining] = useState(false);
  const [updatingShare, setUpdatingShare] = useState(false);

  useEffect(() => {
    if (!id) return;
    let isMounted = true;

    const loadData = async () => {
      setLoading(true);
      try {
        const result = await getConsultationDetails(id);
        if (isMounted) {
          setData(result);
        }
      } catch (err: any) {
        console.error('Failed to load consultation details:', err);
        if (isMounted) {
          setError(err?.response?.data?.detail || 'Could not retrieve consultation details.');
        }
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    };

    loadData();
    return () => {
      isMounted = false;
    };
  }, [id]);

  const handleToggleShare = async (share: boolean) => {
    if (!id || updatingShare) return;
    setUpdatingShare(true);
    try {
      const updated = await setReviewPreference(id, share);
      setData((prev: any) => (prev ? { ...prev, share_with_practitioner: updated.share_with_practitioner } : prev));
    } catch {
      alert('Failed to update practitioner sharing preference.');
    } finally {
      setUpdatingShare(false);
    }
  };

  const handleRefine = async () => {
    if (!id || Object.keys(answers).length === 0) return;
    setIsRefining(true);
    try {
      const result = await triggerAssessment(id, answers);
      setAiResult(result);
      setAnswers({});
    } catch {
      alert('Failed to refine assessment with answers.');
    } finally {
      setIsRefining(false);
    }
  };

  const handleExport = async () => {
    if (!id) return;
    try {
      const blob = await exportData(id);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `eucrasia-record-${id.substring(0, 8)}.json`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch {
      alert('Failed to export record.');
    }
  };

  const handleDelete = async () => {
    if (!id) return;
    if (confirm('Are you sure you want to permanently delete this assessment record? This action cannot be undone.')) {
      try {
        await deleteConsultation(id);
        router.push(`/${locale}`);
      } catch {
        alert('Failed to delete record.');
      }
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50 p-6 md:p-12">
        <div className="max-w-4xl mx-auto space-y-6 animate-pulse">
          <div className="h-10 w-64 bg-slate-200 rounded-lg" />
          <div className="h-48 w-full bg-white border border-slate-200 rounded-2xl" />
          <div className="h-48 w-full bg-white border border-slate-200 rounded-2xl" />
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="min-h-screen bg-slate-50 flex flex-col items-center justify-center p-10 text-center space-y-5">
        <div className="w-12 h-12 rounded-full bg-amber-100 text-amber-700 flex items-center justify-center">
          <AlertTriangle className="w-6 h-6" />
        </div>
        <div className="text-slate-900 font-semibold text-lg">{error || 'Consultation record not found.'}</div>
        <div className="flex gap-3">
          <Button onClick={() => router.push(`/${locale}/assessment/flow`)} variant="primary">
            Start New Assessment
          </Button>
          <Button onClick={() => router.push(`/${locale}`)} variant="secondary">
            Return Home
          </Button>
        </div>
      </div>
    );
  }

  const isReviewed = Boolean(
    data?.clinical_assessment ||
      data?.case_status === 'reviewed' ||
      data?.case_status === 'completed' ||
      (data?.prescriptions && data.prescriptions.length > 0)
  );

  const shareWithPractitioner = data?.share_with_practitioner !== false;
  const intake = data?.intake_response || {};
  const symptoms = data?.symptoms || [];
  const vitals = data?.vitals;
  const reports = data?.reports || [];
  const prescriptions = data?.prescriptions || [];
  const assessment = data?.clinical_assessment;
  const followUp = data?.follow_up;

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 pb-28">
      <div className="max-w-4xl mx-auto px-4 md:px-8 py-8 space-y-6">
        {/* Header */}
        <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2.5 mb-1.5">
              <h1 className="text-2xl font-bold text-slate-900">Assessment & Care Summary</h1>
              <span
                className={`px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                  isReviewed
                    ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                    : shareWithPractitioner
                      ? 'bg-teal-50 text-teal-700 border border-teal-200'
                      : 'bg-slate-100 text-slate-700 border border-slate-200'
                }`}
              >
                {isReviewed
                  ? 'Clinician Reviewed'
                  : shareWithPractitioner
                    ? 'Queued for Practitioner Review'
                    : 'Private Self-Guidance Only'}
              </span>
            </div>
            <p className="text-slate-500 text-xs font-mono">
              Record ID: {id} | Case Status: {(data?.case_status || 'active').toUpperCase()}
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              onClick={handleExport}
              className="inline-flex items-center gap-1.5 px-3 py-2 bg-white border border-slate-300 rounded-xl text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <Download className="w-3.5 h-3.5" /> Export JSON
            </button>
            <button
              onClick={handleDelete}
              className="inline-flex items-center gap-1.5 px-3 py-2 bg-white border border-rose-200 rounded-xl text-xs font-semibold text-rose-700 hover:bg-rose-50"
            >
              <Trash2 className="w-3.5 h-3.5" /> Delete Record
            </button>
          </div>
        </div>

        {/* Linkage 1: Optional Practitioner Sharing Control */}
        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-start gap-3">
            <div
              className={`p-2 rounded-lg mt-0.5 ${
                shareWithPractitioner ? 'bg-teal-50 text-teal-700' : 'bg-slate-100 text-slate-600'
              }`}
            >
              {shareWithPractitioner ? <Stethoscope className="w-4 h-4" /> : <Lock className="w-4 h-4" />}
            </div>
            <div>
              <h2 className="text-sm font-bold text-slate-900">
                Practitioner Portal Sharing (Optional)
              </h2>
              <p className="text-xs text-slate-600 mt-0.5">
                {shareWithPractitioner
                  ? 'This assessment is visible in the Practitioner Case Queue for clinical review and optional prescription.'
                  : 'Private mode active. Practitioners cannot view this assessment unless you turn sharing on.'}
              </p>
            </div>
          </div>
          <button
            type="button"
            disabled={updatingShare}
            onClick={() => handleToggleShare(!shareWithPractitioner)}
            className={`px-4 py-2 rounded-xl text-xs font-semibold border transition-colors shrink-0 ${
              shareWithPractitioner
                ? 'bg-slate-100 border-slate-300 text-slate-800 hover:bg-slate-200'
                : 'bg-teal-700 border-teal-700 text-white hover:bg-teal-800'
            }`}
          >
            {updatingShare
              ? 'Updating...'
              : shareWithPractitioner
                ? 'Make Private (Opt Out)'
                : 'Share with Practitioner'}
          </button>
        </div>

        {/* Patient Recorded Information */}
        <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-5 shadow-sm">
          <div className="flex items-center gap-2 border-b border-slate-200 pb-3">
            <ClipboardList className="w-5 h-5 text-teal-700" />
            <h2 className="text-base font-bold text-slate-900">Patient Reported Information</h2>
          </div>

          <div className="space-y-1.5">
            <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
              Primary Health Concern
            </div>
            <div className="bg-slate-50 border border-slate-200 p-4 rounded-xl text-slate-900 text-sm leading-relaxed">
              {intake?.reason || 'General health evaluation'}
            </div>
          </div>

          {symptoms.length > 0 && (
            <div className="space-y-2">
              <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
                Reported Symptoms ({symptoms.length})
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
                {symptoms.map((s: any, idx: number) => (
                  <div
                    key={idx}
                    className="bg-slate-50 border border-slate-200 p-3 rounded-xl flex justify-between items-center text-sm"
                  >
                    <span className="font-semibold text-slate-900">{s.name}</span>
                    <span className="text-xs bg-teal-50 text-teal-800 font-semibold px-2 py-0.5 rounded border border-teal-200">
                      Severity: {s.severity}/10
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {vitals && (
            <div className="space-y-2">
              <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
                Recorded Vitals
              </div>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                {vitals.heart_rate && (
                  <div className="bg-slate-50 p-3 rounded-xl border border-slate-200 text-center">
                    <div className="text-xs text-slate-500">Heart Rate</div>
                    <div className="text-base font-bold text-slate-900">{vitals.heart_rate} bpm</div>
                  </div>
                )}
                {(vitals.temperature || vitals.temp) && (
                  <div className="bg-slate-50 p-3 rounded-xl border border-slate-200 text-center">
                    <div className="text-xs text-slate-500">Temperature</div>
                    <div className="text-base font-bold text-slate-900">
                      {vitals.temperature || vitals.temp} F
                    </div>
                  </div>
                )}
                {vitals.blood_pressure_systolic && (
                  <div className="bg-slate-50 p-3 rounded-xl border border-slate-200 text-center">
                    <div className="text-xs text-slate-500">Blood Pressure</div>
                    <div className="text-base font-bold text-slate-900">
                      {vitals.blood_pressure_systolic}/{vitals.blood_pressure_diastolic || '--'} mmHg
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {(intake?.medical_history || intake?.medications || intake?.allergies) && (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3 pt-2 border-t border-slate-200">
              {intake?.medical_history && (
                <div>
                  <div className="text-xs font-semibold text-slate-500 uppercase mb-1">Medical History</div>
                  <div className="text-xs text-slate-700 bg-slate-50 p-3 rounded-xl border border-slate-200">
                    {intake.medical_history}
                  </div>
                </div>
              )}
              {intake?.medications && (
                <div>
                  <div className="text-xs font-semibold text-slate-500 uppercase mb-1">Medications</div>
                  <div className="text-xs text-slate-700 bg-slate-50 p-3 rounded-xl border border-slate-200">
                    {intake.medications}
                  </div>
                </div>
              )}
              {intake?.allergies && (
                <div>
                  <div className="text-xs font-semibold text-slate-500 uppercase mb-1">Allergies</div>
                  <div className="text-xs text-slate-700 bg-slate-50 p-3 rounded-xl border border-slate-200">
                    {intake.allergies}
                  </div>
                </div>
              )}
            </div>
          )}

          {reports.length > 0 && (
            <div className="space-y-1.5 pt-2 border-t border-slate-200">
              <div className="text-xs font-semibold text-slate-500 uppercase">Attached Documents</div>
              <div className="flex flex-wrap gap-2">
                {reports.map((r: any, idx: number) => (
                  <div
                    key={idx}
                    className="bg-slate-50 border border-slate-200 px-3 py-1.5 rounded-lg text-xs text-slate-800 flex items-center gap-1.5"
                  >
                    <Paperclip className="w-3.5 h-3.5 text-teal-700" />
                    <span>{r.file_name}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* AI Evaluation Summary */}
        <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-5 shadow-sm">
          <div className="flex items-center justify-between border-b border-slate-200 pb-3">
            <div className="flex items-center gap-2.5">
              <ShieldCheck className="w-5 h-5 text-teal-700" />
              <h2 className="text-base font-bold text-slate-900">Clinical Triage Summary</h2>
            </div>
            <span className="px-2.5 py-1 rounded-full bg-teal-50 text-teal-800 border border-teal-200 text-xs font-semibold">
              Triage Complete
            </span>
          </div>

          {(aiResult?.safetyState === 'EMERGENCY' || aiResult?.safetyState === 'CRISIS') && (
            <div className="p-5 rounded-xl border border-rose-300 bg-rose-50 space-y-3">
              <div className="flex items-center gap-2.5">
                <AlertTriangle className="w-5 h-5 text-rose-700" />
                <h3 className="text-base font-bold text-rose-900">
                  {aiResult.safetyState === 'CRISIS'
                    ? 'Immediate Danger Detected'
                    : 'Urgent Medical Attention Recommended'}
                </h3>
              </div>
              <p className="text-rose-900 text-sm leading-relaxed">
                Your reported symptoms indicate potential urgency. Seek emergency medical evaluation right away or contact Indian emergency services.
              </p>
              <div className="flex flex-wrap gap-3">
                <button
                  onClick={() => router.push(`/${locale}/emergency`)}
                  className="px-4 py-2 bg-rose-700 hover:bg-rose-800 text-white rounded-xl text-xs font-semibold inline-flex items-center gap-1.5"
                >
                  <Ambulance className="w-4 h-4" /> Find Nearest Emergency Care
                </button>
                <a
                  href="tel:112"
                  className="px-4 py-2 bg-white border border-rose-300 text-rose-800 hover:bg-rose-100 rounded-xl text-xs font-semibold inline-flex items-center gap-1.5"
                >
                  <Phone className="w-3.5 h-3.5" /> Call 112 (Emergency)
                </a>
                <a
                  href="tel:108"
                  className="px-4 py-2 bg-white border border-rose-300 text-rose-800 hover:bg-rose-100 rounded-xl text-xs font-semibold inline-flex items-center gap-1.5"
                >
                  <Phone className="w-3.5 h-3.5" /> Call 108 (Ambulance)
                </a>
              </div>
            </div>
          )}

          {aiResult && aiResult.aiAssessment ? (
            (() => {
              try {
                const parsed = JSON.parse(aiResult.aiAssessment);
                return (
                  <div className="space-y-5">
                    <div className="bg-slate-50 border border-slate-200 p-4 rounded-xl space-y-2">
                      <div className="text-xs font-bold text-teal-800 uppercase">Assessment Summary</div>
                      <p className="text-slate-800 leading-relaxed text-sm">{parsed.summary}</p>
                    </div>

                    {parsed.possible_concerns && parsed.possible_concerns.length > 0 && (
                      <div className="space-y-2">
                        <div className="text-xs font-bold text-slate-600 uppercase">
                          Possible Clinical Considerations
                        </div>
                        <div className="grid gap-2">
                          {parsed.possible_concerns.map((concern: string, i: number) => (
                            <div
                              key={i}
                              className="bg-slate-50 border border-slate-200 p-3 rounded-xl text-slate-900 text-sm flex items-center gap-2"
                            >
                              <CheckCircle2 className="w-4 h-4 text-teal-700 shrink-0" />
                              <span>{concern}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {parsed.follow_up_questions && parsed.follow_up_questions.length > 0 && (
                      <div className="space-y-3 pt-4 border-t border-slate-200">
                        <div className="text-xs font-bold text-teal-800 uppercase tracking-wider">
                          Interactive Clinical Refinement
                        </div>
                        <div className="space-y-3">
                          {parsed.follow_up_questions.map((q: string, i: number) => (
                            <div
                              key={i}
                              className="bg-slate-50 p-4 rounded-xl border border-slate-200 space-y-2"
                            >
                              <div className="text-slate-900 text-sm font-semibold">Q: {q}</div>
                              <input
                                type="text"
                                placeholder="Your answer (optional)..."
                                className="w-full bg-white border border-slate-300 px-3 py-2 rounded-lg text-slate-900 text-sm focus:border-teal-600 focus:outline-none"
                                value={answers[q] || ''}
                                onChange={(e) => setAnswers({ ...answers, [q]: e.target.value })}
                              />
                            </div>
                          ))}
                          <div className="flex justify-end">
                            <Button
                              variant="primary"
                              size="sm"
                              onClick={handleRefine}
                              disabled={isRefining || Object.keys(answers).length === 0}
                              isLoading={isRefining}
                            >
                              {isRefining ? 'Refining Analysis...' : 'Submit Answers & Refine'}
                            </Button>
                          </div>
                        </div>
                      </div>
                    )}

                    {parsed.otc_medications && parsed.otc_medications.length > 0 && (
                      <div className="space-y-2.5 pt-3 border-t border-slate-200">
                        <div className="text-xs font-bold text-slate-600 uppercase tracking-wider">
                          Suggested OTC Options (No Prescription Required)
                        </div>
                        <div className="grid gap-2">
                          {parsed.otc_medications.map((med: string, i: number) => (
                            <div
                              key={i}
                              className="flex justify-between items-center bg-slate-50 border border-slate-200 p-3 rounded-xl text-sm"
                            >
                              <div className="flex items-center gap-2">
                                <Pill className="w-4 h-4 text-teal-700" />
                                <span className="text-slate-900 font-medium">{med}</span>
                              </div>
                              <button
                                onClick={() => router.push(`/${locale}/pharmacy?q=${encodeURIComponent(med)}`)}
                                className="px-3 py-1.5 bg-teal-700 hover:bg-teal-800 text-white rounded-lg text-xs font-semibold"
                              >
                                Search Pharmacy
                              </button>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {parsed.home_remedies && parsed.home_remedies.length > 0 && (
                      <div className="space-y-2 pt-3 border-t border-slate-200">
                        <div className="text-xs font-bold text-slate-600 uppercase">Supportive Care</div>
                        <ul className="space-y-1.5 text-sm text-slate-700 list-disc pl-5">
                          {parsed.home_remedies.map((remedy: string, i: number) => (
                            <li key={i}>{remedy}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                );
              } catch {
                return (
                  <p className="text-slate-700 text-sm">
                    Your symptoms and health history have been saved and processed.
                  </p>
                );
              }
            })()
          ) : (
            <p className="text-slate-700 text-sm bg-slate-50 border border-slate-200 p-4 rounded-xl">
              Your assessment summary is saved. {shareWithPractitioner ? 'A clinician can review it in the Practitioner Portal.' : 'Sharing with practitioners is currently turned off.'}
            </p>
          )}

          <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-600">
            <span className="font-semibold text-slate-800">Clinical Notice:</span> AI screening summaries support structured triage and do not replace evaluation by a licensed medical practitioner.
          </div>
        </div>

        {/* Clinician Review & Prescriptions */}
        {isReviewed && (
          <div className="bg-white border-2 border-emerald-200 rounded-2xl p-6 space-y-5 shadow-sm">
            <div className="flex items-center gap-2 border-b border-slate-200 pb-3">
              <CheckCircle2 className="w-5 h-5 text-emerald-700" />
              <h2 className="text-base font-bold text-slate-900">Practitioner Clinical Care Plan</h2>
            </div>

            {assessment && (
              <div className="space-y-4">
                {assessment.diagnostic_impression && (
                  <div>
                    <h3 className="text-xs font-bold uppercase text-slate-500 mb-1">Diagnostic Impression</h3>
                    <div className="bg-slate-50 border border-slate-200 p-3.5 rounded-xl text-slate-900 text-sm">
                      {assessment.diagnostic_impression}
                    </div>
                  </div>
                )}
                {assessment.patient_instructions && (
                  <div>
                    <h3 className="text-xs font-bold uppercase text-slate-500 mb-1">Care Instructions</h3>
                    <div className="bg-slate-50 border border-slate-200 p-3.5 rounded-xl text-slate-900 text-sm whitespace-pre-wrap">
                      {assessment.patient_instructions}
                    </div>
                  </div>
                )}
                {assessment.treatment_plan && (
                  <div>
                    <h3 className="text-xs font-bold uppercase text-slate-500 mb-1">Treatment Plan</h3>
                    <div className="bg-slate-50 border border-slate-200 p-3.5 rounded-xl text-slate-900 text-sm whitespace-pre-wrap">
                      {assessment.treatment_plan}
                    </div>
                  </div>
                )}
              </div>
            )}

            {followUp && followUp.is_required && (
              <div className="bg-blue-50 border border-blue-200 p-4 rounded-xl text-sm text-blue-900">
                <div className="font-semibold">Follow-Up Recommended ({followUp.timeframe_days || 7} days)</div>
                {followUp.instructions && <p className="text-xs mt-1">{followUp.instructions}</p>}
              </div>
            )}

            {prescriptions.length > 0 && (
              <div className="space-y-3 pt-3 border-t border-slate-200">
                <div className="text-xs font-bold uppercase text-slate-600">
                  Issued Prescriptions ({prescriptions.length})
                </div>
                {prescriptions.map((rx: any, idx: number) => (
                  <div key={idx} className="bg-slate-50 border border-slate-200 p-4 rounded-xl space-y-3">
                    <div className="flex justify-between text-xs text-slate-500 border-b border-slate-200 pb-2">
                      <span className="font-mono font-semibold text-slate-700">
                        RX: {String(rx.id).substring(0, 8).toUpperCase()}
                      </span>
                      <span className="text-emerald-700 font-bold uppercase">Status: {rx.status}</span>
                    </div>
                    <div className="space-y-2">
                      {rx.items?.map((item: any, i: number) => (
                        <div key={i} className="flex justify-between items-center text-sm">
                          <div>
                            <span className="font-semibold text-slate-900">{item.medication_name}</span>
                            <span className="text-xs text-slate-600 ml-2">
                              ({item.dosage} | {item.frequency} | {item.duration_days}d)
                            </span>
                          </div>
                          <span className="text-xs font-mono text-slate-600">Qty: {item.quantity}</span>
                        </div>
                      ))}
                    </div>
                    <div className="pt-2 border-t border-slate-200 flex justify-end">
                      <button
                        onClick={() => router.push(`/${locale}/pharmacy/${rx.id}?consultationId=${id}`)}
                        className="inline-flex items-center gap-1.5 px-4 py-2 bg-teal-700 hover:bg-teal-800 text-white rounded-lg text-xs font-semibold"
                      >
                        Order via Pharmacy <ArrowRight className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Next Actions */}
        <div className="bg-white border border-slate-200 p-5 rounded-2xl space-y-4 shadow-sm">
          <div className="text-xs font-bold text-slate-500 uppercase tracking-wider">Next Steps</div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <button
              onClick={() => router.push(`/${locale}/virtual-consultation/browse?consultationId=${id}`)}
              className="flex flex-col items-center gap-2 p-4 bg-teal-50 border border-teal-200 hover:border-teal-400 rounded-xl transition-colors text-center"
            >
              <Stethoscope className="w-5 h-5 text-teal-700" />
              <span className="text-slate-900 font-semibold text-sm">Request Virtual Doctor</span>
              <span className="text-slate-600 text-xs">Consult a practitioner online</span>
            </button>
            <button
              onClick={() => router.push(`/${locale}/emergency`)}
              className="flex flex-col items-center gap-2 p-4 bg-rose-50 border border-rose-200 hover:border-rose-400 rounded-xl transition-colors text-center"
            >
              <Ambulance className="w-5 h-5 text-rose-700" />
              <span className="text-slate-900 font-semibold text-sm">Emergency & Ambulances</span>
              <span className="text-slate-600 text-xs">Find nearest emergency care</span>
            </button>
            <button
              onClick={() => router.push(`/${locale}/pharmacy`)}
              className="flex flex-col items-center gap-2 p-4 bg-slate-50 border border-slate-200 hover:border-slate-300 rounded-xl transition-colors text-center"
            >
              <Home className="w-5 h-5 text-slate-700" />
              <span className="text-slate-900 font-semibold text-sm">Medicine Catalog</span>
              <span className="text-slate-600 text-xs">Browse OTC & prescribed medicines</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
