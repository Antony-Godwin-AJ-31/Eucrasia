'use client';
import React, { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import Link from 'next/link';
import {
  ArrowLeft,
  AlertTriangle,
  ShieldCheck,
  FileText,
  Pill,
  Search,
  Truck,
  CheckCircle2,
  UserCheck,
  Plus,
  Trash2,
} from 'lucide-react';
import { withAuth } from '@/lib/auth/withAuth';
import { useAuth } from '@/lib/auth/useAuth';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { useToast } from '@/lib/hooks/useToast';
import {
  getCase,
  claimCase,
  updateCaseStatus,
  createNote,
  downloadReport,
} from '@/lib/api/cases';
import {
  saveClinicalAssessment,
  saveFollowUpPlan,
  createPrescription,
  completeCase,
  PrescriptionItemData,
} from '@/lib/api/clinical';
import { searchMedicines, MedicineItem } from '@/lib/api/medicines';

function CaseDetailPage() {
  const params = useParams();
  const locale = (params?.locale as string) || 'en';
  const caseId = (params?.id as string) || '';

  const { practitioner } = useAuth();
  const { toast } = useToast();

  const [caseData, setCaseData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [claiming, setClaiming] = useState(false);
  const [activeTab, setActiveTab] = useState<
    'overview' | 'ai' | 'assessment' | 'prescription' | 'followup' | 'notes'
  >('overview');

  // Lifecycle state
  const [currentStatus, setCurrentStatus] = useState<string>('NEW');
  const [updatingStatus, setUpdatingStatus] = useState(false);

  // Clinical Assessment
  const [diagnosticImpression, setDiagnosticImpression] = useState('');
  const [clinicalObservations, setClinicalObservations] = useState('');
  const [treatmentPlan, setTreatmentPlan] = useState('');
  const [patientInstructions, setPatientInstructions] = useState('');
  const [aiAlignment, setAiAlignment] = useState<'accepted' | 'modified' | 'overridden' | 'ignored'>('accepted');
  const [aiOverrideRationale, setAiOverrideRationale] = useState('');
  const [savingAssessment, setSavingAssessment] = useState(false);

  // Prescription Builder + Indian Medicine Autocomplete
  const [rxNotes, setRxNotes] = useState('');
  const [rxValidityDays, setRxValidityDays] = useState(30);
  const [rxItems, setRxItems] = useState<PrescriptionItemData[]>([
    { medication_name: '', dosage: '', frequency: '', duration_days: 5, quantity: 10, instructions: '' },
  ]);
  const [savingRx, setSavingRx] = useState(false);
  const [medSearchIndex, setMedSearchIndex] = useState<number | null>(null);
  const [medSuggestions, setMedSuggestions] = useState<MedicineItem[]>([]);
  const [medSearching, setMedSearching] = useState(false);

  // Follow-Up
  const [followUpRequired, setFollowUpRequired] = useState(false);
  const [followUpDays, setFollowUpDays] = useState<number>(7);
  const [followUpReason, setFollowUpReason] = useState('');
  const [followUpInstructions, setFollowUpInstructions] = useState('');
  const [savingFollowUp, setSavingFollowUp] = useState(false);

  // Case completion
  const [completionNotes, setCompletionNotes] = useState('');
  const [completing, setCompleting] = useState(false);

  // Notes
  const [noteText, setNoteText] = useState('');
  const [isPrivate, setIsPrivate] = useState(true);
  const [addingNote, setAddingNote] = useState(false);

  const fetchCaseDetails = async () => {
    try {
      const data = await getCase(caseId);
      setCaseData(data);
      setCurrentStatus(data.case_status || 'NEW');

      if (data.clinical_assessment) {
        setDiagnosticImpression(data.clinical_assessment.diagnostic_impression || '');
        setClinicalObservations(data.clinical_assessment.clinical_observations || '');
        setTreatmentPlan(data.clinical_assessment.treatment_plan || '');
        setPatientInstructions(data.clinical_assessment.patient_instructions || '');
        const rawAlign = String(data.clinical_assessment.ai_alignment || 'accepted').toLowerCase();
        if (rawAlign === 'modified' || rawAlign === 'overridden' || rawAlign === 'ignored') {
          setAiAlignment(rawAlign);
        } else {
          setAiAlignment('accepted');
        }
        setAiOverrideRationale(data.clinical_assessment.ai_override_rationale || '');
      }

      if (data.follow_up_plan) {
        setFollowUpRequired(data.follow_up_plan.is_required || false);
        setFollowUpDays(data.follow_up_plan.timeframe_days || 7);
        setFollowUpReason(data.follow_up_plan.reason || '');
        setFollowUpInstructions(data.follow_up_plan.instructions || '');
      }
    } catch {
      toast({ message: 'Failed to load case details', variant: 'error' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (caseId) fetchCaseDetails();
  }, [caseId]);

  const isAssignedToMe = Boolean(
    caseData?.assigned_practitioner_id &&
      practitioner?.id &&
      String(caseData.assigned_practitioner_id) === String(practitioner.id)
  );
  const isAdmin =
    practitioner?.role === 'ADMIN' || practitioner?.role === 'SUPER_ADMIN';
  const canEditCase = isAssignedToMe || isAdmin;

  const handleClaimCase = async () => {
    setClaiming(true);
    try {
      await claimCase(caseId);
      toast({ message: 'Case claimed. Clinical review and prescription tools are unlocked.', variant: 'success' });
      await fetchCaseDetails();
    } catch (err: any) {
      toast({ message: err.response?.data?.detail || 'Could not claim case', variant: 'error' });
    } finally {
      setClaiming(false);
    }
  };

  const handleStatusChange = async (newStatus: string) => {
    setUpdatingStatus(true);
    try {
      await updateCaseStatus(caseId, newStatus);
      setCurrentStatus(newStatus);
      toast({ message: 'Case status updated', variant: 'success' });
    } catch (err: any) {
      toast({ message: err.response?.data?.detail || 'Failed to update status', variant: 'error' });
    } finally {
      setUpdatingStatus(false);
    }
  };

  const handleSaveAssessment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!diagnosticImpression.trim() || !treatmentPlan.trim() || !patientInstructions.trim()) {
      toast({ message: 'Fill in diagnostic impression, treatment plan, and patient instructions.', variant: 'error' });
      return;
    }
    setSavingAssessment(true);
    try {
      await saveClinicalAssessment(caseId, {
        diagnostic_impression: diagnosticImpression,
        clinical_observations: clinicalObservations || undefined,
        treatment_plan: treatmentPlan,
        patient_instructions: patientInstructions,
        ai_alignment: aiAlignment,
        ai_override_rationale: aiAlignment !== 'accepted' ? aiOverrideRationale : undefined,
      });
      toast({ message: 'Clinical assessment saved', variant: 'success' });
      fetchCaseDetails();
    } catch (err: any) {
      toast({ message: err.response?.data?.detail || 'Failed to save assessment', variant: 'error' });
    } finally {
      setSavingAssessment(false);
    }
  };

  const handleAddRxItem = () => {
    setRxItems([
      ...rxItems,
      { medication_name: '', dosage: '', frequency: '', duration_days: 5, quantity: 10, instructions: '' },
    ]);
  };

  const handleRemoveRxItem = (index: number) => {
    if (rxItems.length <= 1) return;
    setRxItems(rxItems.filter((_, i) => i !== index));
  };

  const handleRxItemChange = (index: number, field: keyof PrescriptionItemData, value: any) => {
    const updated = [...rxItems];
    updated[index] = { ...updated[index], [field]: value };
    setRxItems(updated);

    if (field === 'medication_name') {
      const q = String(value || '');
      if (q.trim().length >= 2) {
        setMedSearchIndex(index);
        setMedSearching(true);
        searchMedicines(q, 10)
          .then((res) => setMedSuggestions(res))
          .catch(() => setMedSuggestions([]))
          .finally(() => setMedSearching(false));
      } else {
        setMedSuggestions([]);
        setMedSearchIndex(null);
      }
    }
  };

  const handleSelectSuggestedMedicine = (index: number, med: MedicineItem) => {
    const updated = [...rxItems];
    updated[index] = {
      ...updated[index],
      medicine_id: med.id,
      medication_name: `${med.brand_name}${med.generic_name && med.generic_name !== med.brand_name ? ` (${med.generic_name})` : ''}`,
      dosage: med.strength || updated[index].dosage || 'As directed',
      instructions: med.is_heavy_medication
        ? `Schedule ${med.schedule_category} - Monitor closely`
        : updated[index].instructions,
    };
    setRxItems(updated);
    setMedSuggestions([]);
    setMedSearchIndex(null);
  };

  const handleCreatePrescription = async (e: React.FormEvent) => {
    e.preventDefault();
    for (const item of rxItems) {
      if (!item.medication_name.trim() || !item.dosage.trim() || !item.frequency.trim()) {
        toast({ message: 'Fill in medication name, dosage, and frequency for all items.', variant: 'error' });
        return;
      }
    }
    setSavingRx(true);
    try {
      await createPrescription(caseId, {
        items: rxItems,
        notes: rxNotes || undefined,
        validity_days: rxValidityDays,
      });
      toast({ message: 'Prescription issued and linked for patient pharmacy ordering', variant: 'success' });
      setRxItems([{ medication_name: '', dosage: '', frequency: '', duration_days: 5, quantity: 10, instructions: '' }]);
      setRxNotes('');
      fetchCaseDetails();
    } catch (err: any) {
      toast({ message: err.response?.data?.detail || 'Failed to issue prescription', variant: 'error' });
    } finally {
      setSavingRx(false);
    }
  };

  const handleSaveFollowUp = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingFollowUp(true);
    try {
      await saveFollowUpPlan(caseId, {
        is_required: followUpRequired,
        timeframe_days: followUpRequired ? followUpDays : undefined,
        reason: followUpRequired ? followUpReason : undefined,
        instructions: followUpRequired ? followUpInstructions : undefined,
      });
      toast({ message: 'Follow-up plan saved', variant: 'success' });
      fetchCaseDetails();
    } catch (err: any) {
      toast({ message: err.response?.data?.detail || 'Failed to save follow-up plan', variant: 'error' });
    } finally {
      setSavingFollowUp(false);
    }
  };

  const handleCompleteCase = async () => {
    if (!caseData?.clinical_assessment) {
      toast({ message: 'Save a Clinical Assessment before completing the consultation.', variant: 'error' });
      setActiveTab('assessment');
      return;
    }
    setCompleting(true);
    try {
      await completeCase(caseId, completionNotes || undefined);
      toast({ message: 'Consultation completed and published to patient.', variant: 'success' });
      fetchCaseDetails();
    } catch (err: any) {
      toast({ message: err.response?.data?.detail || 'Failed to complete consultation', variant: 'error' });
    } finally {
      setCompleting(false);
    }
  };

  const handleAddNote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!noteText.trim()) return;
    setAddingNote(true);
    try {
      await createNote(caseId, { note_text: noteText, is_private: isPrivate });
      setNoteText('');
      toast({ message: 'Clinician note recorded', variant: 'success' });
      fetchCaseDetails();
    } catch {
      toast({ message: 'Failed to add note', variant: 'error' });
    } finally {
      setAddingNote(false);
    }
  };

  const handleDownloadReport = async (reportId: string, filename: string) => {
    try {
      await downloadReport(caseId, reportId);
      toast({ message: `Downloaded ${filename}`, variant: 'success' });
    } catch {
      toast({ message: 'Failed to download report', variant: 'error' });
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50 p-6 md:p-12">
        <div className="max-w-6xl mx-auto space-y-6 animate-pulse">
          <div className="h-10 w-64 bg-slate-200 rounded-xl" />
          <div className="h-48 w-full bg-white border border-slate-200 rounded-2xl" />
          <div className="h-96 w-full bg-white border border-slate-200 rounded-2xl" />
        </div>
      </div>
    );
  }

  if (!caseData) {
    return (
      <div className="min-h-screen bg-slate-50 p-12 text-center space-y-4">
        <p className="text-slate-900 font-semibold">Case not found or patient opted out of sharing.</p>
        <Link href={`/${locale}/practitioner/cases`}>
          <Button variant="secondary">Back to Case Queue</Button>
        </Link>
      </div>
    );
  }

  const patientData = caseData.patient_data || {};
  const aiData = caseData.ai_data || {};
  const practitionerData = caseData.practitioner_data || {};
  const rxOrders: any[] = caseData.prescription_orders || [];

  const vitals = patientData.vitals;
  const sysBp = vitals?.blood_pressure_systolic ?? vitals?.bp_systolic;
  const diaBp = vitals?.blood_pressure_diastolic ?? vitals?.bp_diastolic;

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 pb-24">
      <div className="max-w-6xl mx-auto p-6 md:p-10 space-y-6">
        {/* Header */}
        <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
          <div>
            <div className="flex items-center gap-2 mb-1.5 text-xs">
              <Link
                href={`/${locale}/practitioner/cases`}
                className="inline-flex items-center gap-1 text-teal-700 hover:text-teal-900 font-semibold"
              >
                <ArrowLeft className="w-3.5 h-3.5" /> Case Queue
              </Link>
              <span className="text-slate-300">/</span>
              <span className="font-mono text-slate-500">REF: {caseId}</span>
            </div>
            <h1 className="text-2xl font-bold text-slate-900">Clinical Decision Workspace</h1>
          </div>

          <div className="flex flex-wrap items-center gap-3 bg-slate-50 border border-slate-200 px-3 py-2 rounded-xl">
            <span className="text-xs text-slate-500 uppercase font-semibold">Lifecycle:</span>
            <select
              value={currentStatus}
              disabled={!canEditCase || updatingStatus || currentStatus === 'COMPLETED'}
              onChange={(e) => handleStatusChange(e.target.value)}
              className="bg-white border border-slate-300 rounded-lg px-3 py-1.5 text-xs font-semibold text-slate-900 focus:outline-none focus:border-teal-600"
            >
              <option value="NEW">NEW</option>
              <option value="UNDER_REVIEW">UNDER REVIEW</option>
              <option value="REVIEWED">REVIEWED</option>
              <option value="FOLLOW_UP_REQUIRED">FOLLOW UP REQUIRED</option>
              <option value="COMPLETED">COMPLETED</option>
            </select>
            {currentStatus === 'COMPLETED' && (
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                FINALIZED
              </span>
            )}
          </div>
        </div>

        {/* Claim Case Banner (Required before clinical writes) */}
        {!canEditCase && (
          <div className="bg-amber-50 border border-amber-300 rounded-2xl p-5 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
            <div className="flex items-start gap-3">
              <UserCheck className="w-5 h-5 text-amber-700 mt-0.5 shrink-0" />
              <div>
                <h3 className="text-sm font-bold text-slate-900">
                  {caseData.assigned_practitioner_id
                    ? 'Assigned to Another Clinician'
                    : 'Unclaimed Patient Assessment'}
                </h3>
                <p className="text-xs text-slate-700 mt-0.5">
                  {caseData.assigned_practitioner_id
                    ? 'This case is currently claimed by another practitioner.'
                    : 'Claim this case to record your Clinical Assessment, Follow-Up Plan, or issue a Prescription.'}
                </p>
              </div>
            </div>
            {!caseData.assigned_practitioner_id && (
              <Button
                variant="primary"
                size="sm"
                isLoading={claiming}
                onClick={handleClaimCase}
                className="shrink-0"
              >
                Claim Case to Begin Review
              </Button>
            )}
          </div>
        )}

        {/* Safety Alert */}
        {aiData.safety_events &&
          aiData.safety_events.length > 0 &&
          aiData.safety_events[0].state !== 'NORMAL' && (
            <div className="bg-rose-50 border border-rose-200 rounded-2xl p-5 flex items-start gap-3">
              <AlertTriangle className="w-5 h-5 text-rose-700 shrink-0 mt-0.5" />
              <div>
                <h3 className="text-sm font-bold text-rose-900">
                  SAFETY ALERT: {aiData.safety_events[0].state}
                </h3>
                <p className="text-xs text-rose-800 mt-1">
                  {aiData.safety_events[0].reason || 'Automated triage detected urgent symptoms.'}
                </p>
              </div>
            </div>
          )}

        {/* Navigation Tabs */}
        <div className="flex overflow-x-auto gap-2 border-b border-slate-200 pb-2">
          {[
            { id: 'overview', label: '1. Intake & Vitals' },
            { id: 'ai', label: '2. AI Support & Alignment' },
            { id: 'assessment', label: '3. Clinical Assessment' },
            { id: 'prescription', label: `4. Prescriptions (${caseData.prescriptions?.length || 0})` },
            { id: 'followup', label: '5. Follow-Up & Finalize' },
            { id: 'notes', label: `6. Notes (${practitionerData.notes?.length || 0})` },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              className={`px-4 py-2 rounded-xl text-xs font-semibold transition-colors whitespace-nowrap ${
                activeTab === tab.id
                  ? 'bg-teal-700 text-white shadow-sm'
                  : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-100'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* TAB 1: Overview */}
        {activeTab === 'overview' && (
          <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-6 shadow-sm">
            <div className="flex items-center justify-between border-b border-slate-200 pb-3">
              <h2 className="text-base font-bold text-slate-900">Patient-Reported Context</h2>
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-50 text-blue-700 border border-blue-200">
                PATIENT SOURCE
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <h4 className="text-xs uppercase font-semibold text-slate-500 mb-1.5">Primary Concern</h4>
                <p className="text-slate-900 text-sm bg-slate-50 p-4 rounded-xl border border-slate-200">
                  {patientData.intake_response?.reason || 'No complaint specified.'}
                </p>
              </div>
              <div>
                <h4 className="text-xs uppercase font-semibold text-slate-500 mb-1.5">History & Allergies</h4>
                <div className="bg-slate-50 p-4 rounded-xl border border-slate-200 text-xs text-slate-700 space-y-1.5">
                  <p>
                    <span className="font-semibold text-slate-900">Medical History:</span>{' '}
                    {patientData.intake_response?.medical_history ||
                      patientData.intake_response?.medicalHistory ||
                      'None recorded'}
                  </p>
                  <p>
                    <span className="font-semibold text-slate-900">Current Medications:</span>{' '}
                    {patientData.intake_response?.medications || 'None recorded'}
                  </p>
                  <p>
                    <span className="font-semibold text-slate-900">Allergies:</span>{' '}
                    {patientData.intake_response?.allergies || 'None recorded'}
                  </p>
                </div>
              </div>
            </div>

            <div>
              <h4 className="text-xs uppercase font-semibold text-slate-500 mb-2">Reported Symptoms</h4>
              {patientData.symptoms && patientData.symptoms.length > 0 ? (
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                  {patientData.symptoms.map((s: any, idx: number) => (
                    <div key={idx} className="bg-slate-50 border border-slate-200 p-3.5 rounded-xl">
                      <div className="flex justify-between items-center mb-1">
                        <span className="font-semibold text-slate-900 text-sm">{s.name}</span>
                        <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-teal-50 text-teal-800 border border-teal-200">
                          {s.severity}/10
                        </span>
                      </div>
                      {s.duration_days && (
                        <p className="text-xs text-slate-500">Duration: {s.duration_days} days</p>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-slate-500">No structured symptoms recorded.</p>
              )}
            </div>

            <div>
              <h4 className="text-xs uppercase font-semibold text-slate-500 mb-2">Recorded Vitals</h4>
              {vitals ? (
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <div className="bg-slate-50 p-3 rounded-xl border border-slate-200">
                    <span className="text-xs text-slate-500 block">Heart Rate</span>
                    <span className="text-base font-bold text-slate-900">
                      {vitals.heart_rate ? `${vitals.heart_rate} bpm` : 'N/A'}
                    </span>
                  </div>
                  <div className="bg-slate-50 p-3 rounded-xl border border-slate-200">
                    <span className="text-xs text-slate-500 block">Temperature</span>
                    <span className="text-base font-bold text-slate-900">
                      {vitals.temperature ? `${vitals.temperature} F` : 'N/A'}
                    </span>
                  </div>
                  <div className="bg-slate-50 p-3 rounded-xl border border-slate-200">
                    <span className="text-xs text-slate-500 block">Blood Pressure</span>
                    <span className="text-base font-bold text-slate-900">
                      {sysBp && diaBp ? `${sysBp}/${diaBp} mmHg` : 'N/A'}
                    </span>
                  </div>
                  <div className="bg-slate-50 p-3 rounded-xl border border-slate-200">
                    <span className="text-xs text-slate-500 block">Weight</span>
                    <span className="text-base font-bold text-slate-900">
                      {vitals.weight_kg ? `${vitals.weight_kg} kg` : 'N/A'}
                    </span>
                  </div>
                </div>
              ) : (
                <p className="text-sm text-slate-500">No vitals provided during intake.</p>
              )}
            </div>

            <div>
              <h4 className="text-xs uppercase font-semibold text-slate-500 mb-2">Uploaded Medical Reports</h4>
              {patientData.reports && patientData.reports.length > 0 ? (
                <div className="flex flex-wrap gap-3">
                  {patientData.reports.map((r: any) => (
                    <div
                      key={r.id}
                      className="bg-slate-50 border border-slate-200 p-3 rounded-xl flex items-center justify-between gap-4 min-w-[260px]"
                    >
                      <div className="flex items-center gap-2 truncate">
                        <FileText className="w-4 h-4 text-teal-700 shrink-0" />
                        <div className="truncate">
                          <p className="text-xs font-semibold text-slate-900 truncate">{r.file_name}</p>
                          <span className="text-[11px] text-slate-500">
                            {r.file_size ? `${(r.file_size / 1024).toFixed(1)} KB` : 'File'}
                          </span>
                        </div>
                      </div>
                      <Button variant="secondary" size="sm" onClick={() => handleDownloadReport(r.id, r.file_name)}>
                        Download
                      </Button>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-slate-500">No documents uploaded.</p>
              )}
            </div>
          </div>
        )}

        {/* TAB 2: AI Support */}
        {activeTab === 'ai' && (
          <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-5 shadow-sm">
            <div className="flex items-center justify-between border-b border-slate-200 pb-3">
              <h2 className="text-base font-bold text-slate-900">AI Triage Support</h2>
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-50 text-amber-800 border border-amber-200">
                ADVISORY ONLY
              </span>
            </div>

            {aiData.safety_events && aiData.safety_events.length > 0 ? (
              <div className="space-y-2">
                {aiData.safety_events.map((se: any, idx: number) => (
                  <div key={idx} className="bg-slate-50 p-4 rounded-xl border border-slate-200 text-sm">
                    <div className="flex items-center justify-between mb-1">
                      <span className="font-semibold text-slate-900">Safety State: {se.state}</span>
                    </div>
                    <p className="text-slate-600 text-xs">{se.reason}</p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-slate-600">No urgent triage flags recorded.</p>
            )}

            <div className="bg-slate-50 p-4 rounded-xl border border-slate-200 space-y-3">
              <h4 className="text-sm font-bold text-slate-900">Practitioner Alignment with AI Triage</h4>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                {(['accepted', 'modified', 'overridden', 'ignored'] as const).map((mode) => (
                  <button
                    key={mode}
                    type="button"
                    onClick={() => setAiAlignment(mode)}
                    className={`py-2 px-3 rounded-xl text-xs font-semibold uppercase border transition-colors ${
                      aiAlignment === mode
                        ? 'bg-teal-700 text-white border-teal-700'
                        : 'bg-white text-slate-700 border-slate-300 hover:bg-slate-100'
                    }`}
                  >
                    {mode}
                  </button>
                ))}
              </div>
              {aiAlignment !== 'accepted' && (
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">
                    Modification / Override Rationale
                  </label>
                  <textarea
                    value={aiOverrideRationale}
                    onChange={(e) => setAiOverrideRationale(e.target.value)}
                    placeholder="Document clinical justification..."
                    rows={2}
                    className="w-full bg-white border border-slate-300 rounded-xl p-3 text-sm text-slate-900 focus:outline-none focus:border-teal-600"
                  />
                </div>
              )}
            </div>
          </div>
        )}

        {/* TAB 3: Clinical Assessment */}
        {activeTab === 'assessment' && (
          <form onSubmit={handleSaveAssessment} className="bg-white border border-slate-200 rounded-2xl p-6 space-y-5 shadow-sm">
            <div className="flex items-center justify-between border-b border-slate-200 pb-3">
              <h2 className="text-base font-bold text-slate-900">Clinical Assessment & Care Plan</h2>
              <ShieldCheck className="w-5 h-5 text-teal-700" />
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">
                  Diagnostic Impression *
                </label>
                <Input
                  type="text"
                  value={diagnosticImpression}
                  onChange={(e) => setDiagnosticImpression(e.target.value)}
                  placeholder="e.g. Acute Viral Upper Respiratory Infection"
                  required
                />
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">
                  Clinical Observations (Optional)
                </label>
                <textarea
                  value={clinicalObservations}
                  onChange={(e) => setClinicalObservations(e.target.value)}
                  placeholder="Examination notes and vital interpretation..."
                  rows={3}
                  className="w-full bg-white border border-slate-300 rounded-xl p-3 text-sm text-slate-900 focus:outline-none focus:border-teal-600"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">
                  Treatment Plan *
                </label>
                <textarea
                  value={treatmentPlan}
                  onChange={(e) => setTreatmentPlan(e.target.value)}
                  placeholder="Rest, hydration, optional medication or follow-up diagnostics..."
                  rows={3}
                  className="w-full bg-white border border-slate-300 rounded-xl p-3 text-sm text-slate-900 focus:outline-none focus:border-teal-600"
                  required
                />
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">
                  Patient Care Instructions *
                </label>
                <textarea
                  value={patientInstructions}
                  onChange={(e) => setPatientInstructions(e.target.value)}
                  placeholder="Clear instructions shown directly on patient outcome..."
                  rows={3}
                  className="w-full bg-white border border-slate-300 rounded-xl p-3 text-sm text-slate-900 focus:outline-none focus:border-teal-600"
                  required
                />
              </div>
            </div>

            <div className="flex justify-end pt-3 border-t border-slate-200">
              <Button type="submit" variant="primary" isLoading={savingAssessment} disabled={!canEditCase}>
                Save Clinical Assessment
              </Button>
            </div>
          </form>
        )}

        {/* TAB 4: Prescription Builder (Linkage 2 Optional -> Linkage 5 Partner Order) */}
        {activeTab === 'prescription' && (
          <div className="space-y-6">
            <div className="bg-blue-50 border border-blue-200 rounded-2xl p-4 text-xs text-blue-900">
              <span className="font-bold">Optional Prescription Step:</span> Prescriptions are only required if you are prescribing medicines. Issued prescriptions become available for patient pharmacy checkout and delivery partner dispatch.
            </div>

            {/* Issued Prescriptions + Order Status */}
            {caseData.prescriptions && caseData.prescriptions.length > 0 && (
              <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4 shadow-sm">
                <h3 className="text-base font-bold text-slate-900">Issued Prescriptions & Delivery Status</h3>
                <div className="space-y-3">
                  {caseData.prescriptions.map((rx: any) => {
                    const order = rxOrders.find((o) => o.prescription_id === String(rx.id));
                    return (
                      <div key={rx.id} className="bg-slate-50 border border-slate-200 p-4 rounded-xl space-y-3">
                        <div className="flex flex-wrap justify-between items-center gap-2 text-xs">
                          <span className="font-mono font-semibold text-slate-700">
                            RX ID: {String(rx.id).substring(0, 8).toUpperCase()}
                          </span>
                          <div className="flex items-center gap-2">
                            <span className="px-2.5 py-0.5 rounded-full font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                              {rx.status}
                            </span>
                            {order && (
                              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full font-semibold bg-blue-50 text-blue-800 border border-blue-200">
                                <Truck className="w-3 h-3" /> Order: {order.status}
                                {order.pharmacy_name ? ` (${order.pharmacy_name})` : ''}
                              </span>
                            )}
                          </div>
                        </div>
                        <div className="divide-y divide-slate-200">
                          {rx.items.map((item: any) => (
                            <div key={item.id} className="py-2 flex justify-between items-center text-sm">
                              <div>
                                <span className="font-semibold text-slate-900">{item.medication_name}</span>{' '}
                                <span className="text-slate-600">| {item.dosage}</span>
                                <p className="text-xs text-slate-500">
                                  {item.frequency} | Qty: {item.quantity} | {item.duration_days} days
                                </p>
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {/* New Prescription Creator with Indian Medicine Search */}
            <form onSubmit={handleCreatePrescription} className="bg-white border border-slate-200 rounded-2xl p-6 space-y-5 shadow-sm">
              <div className="flex items-center justify-between border-b border-slate-200 pb-3">
                <div>
                  <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                    <Pill className="w-4 h-4 text-teal-700" /> Issue Clinical Prescription
                  </h2>
                  <p className="text-xs text-slate-500 mt-0.5">
                    Search from 246,000+ in-production Indian medicines or enter custom formulation.
                  </p>
                </div>
                <Button type="button" variant="secondary" size="sm" onClick={handleAddRxItem}>
                  <Plus className="w-3.5 h-3.5 mr-1" /> Add Medicine
                </Button>
              </div>

              <div className="space-y-4">
                {rxItems.map((item, idx) => (
                  <div key={idx} className="bg-slate-50 border border-slate-200 p-4 rounded-xl space-y-3">
                    <div className="flex justify-between items-center">
                      <span className="text-xs font-bold text-slate-600 uppercase">
                        Medication #{idx + 1}
                      </span>
                      {rxItems.length > 1 && (
                        <button
                          type="button"
                          onClick={() => handleRemoveRxItem(idx)}
                          className="inline-flex items-center gap-1 text-xs font-semibold text-rose-600 hover:text-rose-800"
                        >
                          <Trash2 className="w-3.5 h-3.5" /> Remove
                        </button>
                      )}
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                      <div className="relative">
                        <label className="block text-xs font-semibold text-slate-700 mb-1">
                          Medication Name (Catalog Search) *
                        </label>
                        <div className="relative">
                          <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-3" />
                          <input
                            type="text"
                            value={item.medication_name}
                            onChange={(e) => handleRxItemChange(idx, 'medication_name', e.target.value)}
                            placeholder="Type brand or generic (e.g. Dolo, Augmentin)"
                            className="w-full pl-8 pr-3 py-2 bg-white border border-slate-300 rounded-lg text-sm text-slate-900 focus:border-teal-600 focus:outline-none"
                            required
                          />
                        </div>
                        {medSearchIndex === idx && (medSearching || medSuggestions.length > 0) && (
                          <div className="absolute z-30 left-0 right-0 mt-1 bg-white border border-slate-200 rounded-xl shadow-lg max-h-60 overflow-y-auto">
                            {medSearching ? (
                              <div className="p-3 text-xs text-slate-500">Searching Indian medicine catalog...</div>
                            ) : (
                              medSuggestions.map((med) => (
                                <button
                                  key={med.id}
                                  type="button"
                                  onClick={() => handleSelectSuggestedMedicine(idx, med)}
                                  className="w-full text-left px-3 py-2 hover:bg-teal-50 border-b border-slate-100 last:border-0 text-xs"
                                >
                                  <div className="flex justify-between items-center">
                                    <span className="font-semibold text-slate-900">{med.brand_name}</span>
                                    <span className="font-mono text-slate-600">
                                      {med.mrp_inr ? `Rs. ${med.mrp_inr.toFixed(0)}` : ''}
                                    </span>
                                  </div>
                                  <div className="text-[11px] text-slate-500 flex justify-between mt-0.5">
                                    <span className="truncate max-w-[200px]">{med.generic_name}</span>
                                    <span className="font-semibold text-teal-800">
                                      {med.is_heavy_medication
                                        ? 'Heavy Controlled'
                                        : med.requires_prescription
                                          ? med.schedule_category
                                          : 'OTC'}
                                    </span>
                                  </div>
                                </button>
                              ))
                            )}
                          </div>
                        )}
                      </div>

                      <Input
                        label="Dosage *"
                        type="text"
                        value={item.dosage}
                        onChange={(e) => handleRxItemChange(idx, 'dosage', e.target.value)}
                        placeholder="e.g. 650 mg / 1 tablet"
                        required
                      />
                      <Input
                        label="Frequency *"
                        type="text"
                        value={item.frequency}
                        onChange={(e) => handleRxItemChange(idx, 'frequency', e.target.value)}
                        placeholder="e.g. Twice daily after meals"
                        required
                      />
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                      <Input
                        label="Duration (Days)"
                        type="number"
                        min="1"
                        value={item.duration_days.toString()}
                        onChange={(e) =>
                          handleRxItemChange(idx, 'duration_days', parseInt(e.target.value, 10) || 1)
                        }
                        required
                      />
                      <Input
                        label="Total Quantity"
                        type="number"
                        min="1"
                        value={item.quantity.toString()}
                        onChange={(e) =>
                          handleRxItemChange(idx, 'quantity', parseInt(e.target.value, 10) || 1)
                        }
                        required
                      />
                      <Input
                        label="Instructions (Optional)"
                        type="text"
                        value={item.instructions || ''}
                        onChange={(e) => handleRxItemChange(idx, 'instructions', e.target.value)}
                        placeholder="e.g. Complete full course"
                      />
                    </div>
                  </div>
                ))}
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <Input
                  label="Prescription Validity (Days)"
                  type="number"
                  min="1"
                  max="365"
                  value={rxValidityDays.toString()}
                  onChange={(e) => setRxValidityDays(parseInt(e.target.value, 10) || 30)}
                />
                <Input
                  label="Pharmacy Instructions (Optional)"
                  type="text"
                  value={rxNotes}
                  onChange={(e) => setRxNotes(e.target.value)}
                  placeholder="e.g. Generic equivalent acceptable"
                />
              </div>

              <div className="flex justify-end pt-3 border-t border-slate-200">
                <Button type="submit" variant="primary" isLoading={savingRx} disabled={!canEditCase}>
                  Issue Prescription
                </Button>
              </div>
            </form>
          </div>
        )}

        {/* TAB 5: Follow-Up & Finalize */}
        {activeTab === 'followup' && (
          <div className="space-y-6">
            <form onSubmit={handleSaveFollowUp} className="bg-white border border-slate-200 rounded-2xl p-6 space-y-5 shadow-sm">
              <div className="border-b border-slate-200 pb-3">
                <h2 className="text-base font-bold text-slate-900">Follow-Up Care Plan</h2>
              </div>

              <label className="flex items-center gap-2.5 cursor-pointer">
                <input
                  type="checkbox"
                  checked={followUpRequired}
                  onChange={(e) => setFollowUpRequired(e.target.checked)}
                  className="rounded border-slate-300 text-teal-700 h-4 w-4"
                />
                <span className="text-sm font-medium text-slate-900">
                  Follow-up consultation recommended
                </span>
              </label>

              {followUpRequired && (
                <div className="space-y-4">
                  <Input
                    label="Review Timeframe (Days)"
                    type="number"
                    min="1"
                    value={followUpDays.toString()}
                    onChange={(e) => setFollowUpDays(parseInt(e.target.value, 10) || 7)}
                    required
                  />
                  <Input
                    label="Reason for Follow-Up"
                    type="text"
                    value={followUpReason}
                    onChange={(e) => setFollowUpReason(e.target.value)}
                    placeholder="e.g. Monitor symptom resolution"
                  />
                  <textarea
                    value={followUpInstructions}
                    onChange={(e) => setFollowUpInstructions(e.target.value)}
                    placeholder="Specific instructions if symptoms persist..."
                    rows={2}
                    className="w-full bg-white border border-slate-300 rounded-xl p-3 text-sm text-slate-900"
                  />
                </div>
              )}

              <div className="flex justify-end pt-3 border-t border-slate-200">
                <Button type="submit" variant="secondary" isLoading={savingFollowUp} disabled={!canEditCase}>
                  Save Follow-Up Plan
                </Button>
              </div>
            </form>

            <div className="bg-white border border-emerald-200 rounded-2xl p-6 space-y-4 shadow-sm">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-5 h-5 text-emerald-700" />
                <h3 className="text-base font-bold text-slate-900">Finalize & Complete Case</h3>
              </div>
              <p className="text-xs text-slate-600">
                Prescriptions are optional. You can finalize this consultation as soon as your Clinical Assessment is recorded.
              </p>
              <Input
                label="Final Discharge Remarks (Optional)"
                type="text"
                value={completionNotes}
                onChange={(e) => setCompletionNotes(e.target.value)}
                placeholder="e.g. Assessment finalized without medication"
              />
              <Button
                type="button"
                variant="primary"
                disabled={!canEditCase || currentStatus === 'COMPLETED'}
                isLoading={completing}
                onClick={handleCompleteCase}
              >
                {currentStatus === 'COMPLETED' ? 'Case Completed' : 'Complete & Publish Care Outcome'}
              </Button>
            </div>
          </div>
        )}

        {/* TAB 6: Clinician Notes */}
        {activeTab === 'notes' && (
          <section className="bg-white border border-slate-200 rounded-2xl p-6 space-y-5 shadow-sm">
            <div className="flex items-center justify-between border-b border-slate-200 pb-3">
              <h2 className="text-base font-bold text-slate-900">Clinician Notes</h2>
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-slate-100 text-slate-700 border border-slate-200">
                CLINICIAN WORKSPACE
              </span>
            </div>

            <form onSubmit={handleAddNote} className="space-y-3">
              <textarea
                value={noteText}
                onChange={(e) => setNoteText(e.target.value)}
                placeholder="Document clinical reasoning or differential notes..."
                rows={3}
                className="w-full bg-white border border-slate-300 rounded-xl p-3 text-sm text-slate-900 focus:outline-none focus:border-teal-600"
                required
              />
              <div className="flex justify-between items-center">
                <label className="flex items-center gap-2 text-xs text-slate-600 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={isPrivate}
                    onChange={(e) => setIsPrivate(e.target.checked)}
                    className="rounded border-slate-300 text-teal-700"
                  />
                  Private Note (hidden from patient summary)
                </label>
                <Button type="submit" size="sm" variant="primary" isLoading={addingNote}>
                  Add Note
                </Button>
              </div>
            </form>

            <div className="space-y-3 pt-2">
              {practitionerData.notes && practitionerData.notes.length > 0 ? (
                practitionerData.notes.map((note: any) => (
                  <div key={note.id} className="bg-slate-50 border border-slate-200 p-4 rounded-xl space-y-1">
                    <div className="flex justify-between items-center text-xs text-slate-500">
                      <span>{new Date(note.created_at).toLocaleString()}</span>
                      {note.is_private && <span className="font-semibold text-slate-700">Private</span>}
                    </div>
                    <p className="text-sm text-slate-900 whitespace-pre-wrap">{note.note_text}</p>
                  </div>
                ))
              ) : (
                <p className="text-sm text-slate-500">No clinician notes recorded yet.</p>
              )}
            </div>
          </section>
        )}
      </div>
    </div>
  );
}

export default withAuth(CaseDetailPage);
