'use client';

import React, { useState, useEffect } from 'react';
import { useRouter, useParams } from 'next/navigation';
import {
  FileText,
  Paperclip,
  Upload,
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  Plus,
  X,
  Stethoscope,
  ShieldCheck,
} from 'lucide-react';
import { useIntakeStore } from '@/stores/intakeStore';
import { useSessionStore } from '@/stores/sessionStore';
import {
  createConsultation,
  saveIntake,
  saveSymptom,
  saveVitals,
  uploadReport,
  setReviewPreference,
  triggerAssessment,
} from '@/lib/api/consultations';

const STEPS = [
  { key: 'clinical_context', label: 'Symptoms & Context' },
  { key: 'medical_profile', label: 'Medical Profile' },
  { key: 'environmental', label: 'Reports & Review' },
];

export default function AssessmentFlowPage() {
  const router = useRouter();
  const params = useParams();
  const locale = (params?.locale as string) || 'en';

  const [currentStep, setCurrentStep] = useState(0);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [attachedFiles, setAttachedFiles] = useState<File[]>([]);
  const [shareWithPractitioner, setShareWithPractitioner] = useState(true);

  const store = useIntakeStore();
  const sessionStore = useSessionStore();

  const [newSymptom, setNewSymptom] = useState({ description: '', severity: 5, duration: '' });

  useEffect(() => {
    if (!sessionStore.isInitialized) {
      sessionStore.initSession().catch(() => {});
    }
  }, [sessionStore.isInitialized]);

  const handleNext = () => {
    if (currentStep < STEPS.length - 1) {
      setCurrentStep((curr) => curr + 1);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    } else {
      handleSubmit();
    }
  };

  const handleBack = () => {
    if (currentStep > 0) {
      setCurrentStep((curr) => curr - 1);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const filesArray = Array.from(e.target.files);
      setAttachedFiles((prev) => [...prev, ...filesArray]);
    }
  };

  const removeFile = (index: number) => {
    setAttachedFiles((prev) => prev.filter((_, i) => i !== index));
  };

  const handleSubmit = async () => {
    setIsSubmitting(true);
    setError(null);
    try {
      if (!sessionStore.isInitialized) {
        try {
          await sessionStore.initSession();
        } catch {}
      }

      const consultation = await createConsultation();
      store.setConsultationId(consultation.id);

      const intakeData = store.getIntakeData();
      await saveIntake(consultation.id, intakeData);

      if (store.symptoms.length > 0) {
        for (const s of store.symptoms) {
          try {
            await saveSymptom(consultation.id, {
              name: s.description,
              severity: s.severity,
              duration_days: parseInt(s.duration, 10) || 1,
              notes: s.duration,
            });
          } catch {}
        }
      }

      if (store.vitals && Object.keys(store.vitals).length > 0) {
        try {
          await saveVitals(consultation.id, {
            heart_rate: store.vitals.heartRate,
            temperature: store.vitals.temperature,
            blood_pressure_systolic: store.vitals.bloodPressureSys,
            blood_pressure_diastolic: store.vitals.bloodPressureDia,
          });
        } catch {}
      }

      if (attachedFiles.length > 0) {
        for (const file of attachedFiles) {
          try {
            await uploadReport(consultation.id, file);
          } catch {}
        }
      }

      await setReviewPreference(consultation.id, shareWithPractitioner);

      const result = await triggerAssessment(consultation.id);
      store.setAiResult(result);

      router.push(`/${locale}/assessment/result/${consultation.id}`);
    } catch (err: any) {
      console.error('Assessment submission error:', err);
      setError(err.response?.data?.detail || 'Failed to submit assessment. Please try again.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const addSymptom = () => {
    if (newSymptom.description.trim()) {
      store.addSymptom(newSymptom);
      setNewSymptom({ description: '', severity: 5, duration: '' });
    }
  };

  const stepName = STEPS[currentStep].key;

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 pb-32">
      <div className="max-w-4xl mx-auto px-4 md:px-8 py-8 md:py-12">
        <div className="mb-8">
          <p className="text-xs font-semibold uppercase tracking-wider text-teal-700 mb-2">
            Structured Clinical Intake
          </p>
          <h1 className="text-3xl md:text-4xl font-bold text-slate-900 tracking-tight mb-2">
            Health Assessment
          </h1>
          <p className="text-slate-600 text-sm md:text-base">
            Provide structured symptom context, medical history, and optional clinician sharing preferences.
          </p>
        </div>

        {/* Step Progress Bar */}
        <div className="mb-8 grid grid-cols-3 gap-3">
          {STEPS.map((step, idx) => (
            <div key={step.key} className="space-y-2">
              <div
                className={`h-2 w-full rounded-full transition-colors ${
                  idx <= currentStep ? 'bg-teal-700' : 'bg-slate-200'
                }`}
              />
              <div
                className={`text-xs font-semibold ${
                  idx <= currentStep ? 'text-teal-800' : 'text-slate-400'
                }`}
              >
                {idx + 1}. {step.label}
              </div>
            </div>
          ))}
        </div>

        <div className="bg-white border border-slate-200 rounded-2xl p-6 md:p-8 shadow-sm">
          {error && (
            <div className="bg-rose-50 border border-rose-200 text-rose-800 p-4 rounded-xl mb-6 text-sm flex items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0 text-rose-600" />
                <span>{error}</span>
              </div>
              <button
                onClick={() => setError(null)}
                className="text-rose-500 hover:text-rose-800 p-1"
                aria-label="Dismiss error"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          )}

          {/* STEP 1 */}
          {stepName === 'clinical_context' && (
            <div className="space-y-6">
              <div className="border-b border-slate-200 pb-4">
                <h2 className="text-xl font-bold text-slate-900">Primary Complaint & Context</h2>
                <p className="text-slate-500 text-sm mt-1">
                  Describe your main concern and track individual symptoms with severity.
                </p>
              </div>

              <div>
                <label className="block text-sm font-semibold text-slate-800 mb-2">
                  Primary Reason for Assessment *
                </label>
                <textarea
                  className="w-full p-4 bg-white border border-slate-300 text-slate-900 rounded-xl focus:border-teal-600 focus:ring-2 focus:ring-teal-600/20 focus:outline-none h-28 placeholder:text-slate-400 text-sm"
                  value={store.reason}
                  onChange={(e) => store.setReason(e.target.value)}
                  placeholder="Example: Persistent fever (101 F) and dry cough for the past 3 days"
                  autoFocus
                />
              </div>

              <div className="grid md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600 mb-1.5">
                    Onset (When did it start?)
                  </label>
                  <input
                    type="text"
                    className="w-full px-3.5 py-2.5 bg-white border border-slate-300 text-slate-900 rounded-xl focus:border-teal-600 focus:outline-none text-sm"
                    value={store.onset}
                    onChange={(e) => store.setDeepContext('onset', e.target.value)}
                    placeholder="Example: 3 days ago, gradual"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600 mb-1.5">
                    Triggers (What worsens it?)
                  </label>
                  <input
                    type="text"
                    className="w-full px-3.5 py-2.5 bg-white border border-slate-300 text-slate-900 rounded-xl focus:border-teal-600 focus:outline-none text-sm"
                    value={store.triggers}
                    onChange={(e) => store.setDeepContext('triggers', e.target.value)}
                    placeholder="Example: Lying flat, deep inhalation"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600 mb-1.5">
                  Associated Symptoms
                </label>
                <input
                  type="text"
                  className="w-full px-3.5 py-2.5 bg-white border border-slate-300 text-slate-900 rounded-xl focus:border-teal-600 focus:outline-none text-sm"
                  value={store.associatedSymptoms}
                  onChange={(e) => store.setDeepContext('associatedSymptoms', e.target.value)}
                  placeholder="Example: Body ache, mild headache, loss of appetite"
                />
              </div>

              <div className="pt-4 border-t border-slate-200">
                <label className="block text-sm font-semibold text-slate-800 mb-3">
                  Specific Symptom Tracker
                </label>
                <div className="bg-slate-50 border border-slate-200 p-4 rounded-xl mb-4">
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                    <input
                      type="text"
                      placeholder="Symptom name (e.g. Fever)"
                      className="w-full px-3 py-2.5 bg-white border border-slate-300 text-slate-900 rounded-lg focus:border-teal-600 focus:outline-none text-sm"
                      value={newSymptom.description}
                      onChange={(e) => setNewSymptom({ ...newSymptom, description: e.target.value })}
                    />
                    <div className="flex flex-col justify-center">
                      <div className="flex justify-between mb-1">
                        <span className="text-xs text-slate-600">Severity</span>
                        <span className="text-xs font-semibold text-slate-900">
                          {newSymptom.severity}/10
                        </span>
                      </div>
                      <input
                        type="range"
                        min="1"
                        max="10"
                        className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-teal-700"
                        value={newSymptom.severity}
                        onChange={(e) =>
                          setNewSymptom({ ...newSymptom, severity: parseInt(e.target.value, 10) })
                        }
                      />
                    </div>
                    <div className="flex gap-2">
                      <input
                        type="text"
                        placeholder="Duration (days)"
                        className="w-full px-3 py-2.5 bg-white border border-slate-300 text-slate-900 rounded-lg focus:border-teal-600 focus:outline-none text-sm"
                        value={newSymptom.duration}
                        onChange={(e) => setNewSymptom({ ...newSymptom, duration: e.target.value })}
                      />
                      <button
                        type="button"
                        onClick={addSymptom}
                        className="bg-teal-700 hover:bg-teal-800 text-white px-3.5 rounded-lg font-semibold transition-colors shrink-0 inline-flex items-center gap-1 text-sm"
                      >
                        <Plus className="w-4 h-4" /> Add
                      </button>
                    </div>
                  </div>
                </div>

                {store.symptoms.length > 0 && (
                  <div className="space-y-2">
                    {store.symptoms.map((s, idx) => (
                      <div
                        key={idx}
                        className="flex justify-between items-center p-3.5 bg-white border border-slate-200 rounded-xl"
                      >
                        <div>
                          <span className="font-semibold text-slate-900 text-sm">{s.description}</span>
                          <div className="text-xs text-slate-500 mt-0.5 font-mono">
                            Severity: {s.severity}/10 | Duration: {s.duration || 'Not specified'}
                          </div>
                        </div>
                        <button
                          type="button"
                          onClick={() => store.removeSymptom(idx)}
                          className="text-rose-600 hover:text-rose-800 text-xs font-semibold px-2 py-1"
                        >
                          Remove
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* STEP 2 */}
          {stepName === 'medical_profile' && (
            <div className="space-y-6">
              <div className="border-b border-slate-200 pb-4">
                <h2 className="text-xl font-bold text-slate-900">Comprehensive Medical Profile</h2>
                <p className="text-slate-500 text-sm mt-1">
                  Providing allergies, existing conditions, and vitals improves triage accuracy.
                </p>
              </div>

              <div className="grid md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600 mb-1.5">
                    Past Medical History
                  </label>
                  <textarea
                    className="w-full p-3 bg-white border border-slate-300 text-slate-900 rounded-xl focus:border-teal-600 focus:outline-none h-24 text-sm"
                    value={store.medicalHistory}
                    onChange={(e) => store.setMedicalProfileText('medicalHistory', e.target.value)}
                    placeholder="Asthma, Type 2 Diabetes, Hypertension..."
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600 mb-1.5">
                    Current Medications
                  </label>
                  <textarea
                    className="w-full p-3 bg-white border border-slate-300 text-slate-900 rounded-xl focus:border-teal-600 focus:outline-none h-24 text-sm"
                    value={store.medications}
                    onChange={(e) => store.setMedicalProfileText('medications', e.target.value)}
                    placeholder="Metformin 500mg, Amlodipine 5mg..."
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600 mb-1.5">
                    Known Allergies
                  </label>
                  <textarea
                    className="w-full p-3 bg-white border border-slate-300 text-slate-900 rounded-xl focus:border-teal-600 focus:outline-none h-24 text-sm"
                    value={store.allergies}
                    onChange={(e) => store.setMedicalProfileText('allergies', e.target.value)}
                    placeholder="Penicillin, Sulfa drugs, Peanuts..."
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600 mb-1.5">
                    Past Surgeries / Hospitalizations
                  </label>
                  <textarea
                    className="w-full p-3 bg-white border border-slate-300 text-slate-900 rounded-xl focus:border-teal-600 focus:outline-none h-24 text-sm"
                    value={store.surgeries}
                    onChange={(e) => store.setMedicalProfileText('surgeries', e.target.value)}
                    placeholder="Appendectomy 2019..."
                  />
                </div>
                <div className="md:col-span-2">
                  <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600 mb-1.5">
                    Family History
                  </label>
                  <textarea
                    className="w-full p-3 bg-white border border-slate-300 text-slate-900 rounded-xl focus:border-teal-600 focus:outline-none h-20 text-sm"
                    value={store.familyHistory}
                    onChange={(e) => store.setMedicalProfileText('familyHistory', e.target.value)}
                    placeholder="Cardiovascular disease, Diabetes..."
                  />
                </div>
              </div>

              <div className="bg-slate-50 border border-slate-200 p-4 rounded-xl">
                <label className="block text-xs font-semibold uppercase tracking-wide text-slate-700 mb-3">
                  Lifestyle Risk Factors
                </label>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  {[
                    { key: 'smoker' as const, label: 'Smoking / Tobacco' },
                    { key: 'alcohol' as const, label: 'Alcohol Use' },
                    { key: 'drugAbuse' as const, label: 'Other Substance Use' },
                  ].map((item) => (
                    <label
                      key={item.key}
                      className="flex items-center gap-2.5 cursor-pointer p-3 rounded-lg border border-slate-200 bg-white hover:border-teal-400"
                    >
                      <input
                        type="checkbox"
                        className="w-4 h-4 rounded border-slate-300 text-teal-700 focus:ring-teal-600"
                        checked={store.lifestyle?.[item.key] || false}
                        onChange={(e) => store.setLifestyle({ [item.key]: e.target.checked })}
                      />
                      <span className="text-sm font-medium text-slate-800">{item.label}</span>
                    </label>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-sm font-semibold text-slate-800 mb-3">
                  Current Vitals (Optional)
                </label>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  <div>
                    <label className="block text-xs text-slate-600 mb-1">Heart Rate (bpm)</label>
                    <input
                      type="number"
                      min="0"
                      className="w-full px-3 py-2.5 bg-white border border-slate-300 text-slate-900 rounded-lg focus:border-teal-600 focus:outline-none text-sm"
                      value={store.vitals.heartRate || ''}
                      onChange={(e) =>
                        store.setVitals({ heartRate: parseInt(e.target.value, 10) || undefined })
                      }
                      placeholder="72"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-slate-600 mb-1">Temperature (F)</label>
                    <input
                      type="number"
                      step="0.1"
                      className="w-full px-3 py-2.5 bg-white border border-slate-300 text-slate-900 rounded-lg focus:border-teal-600 focus:outline-none text-sm"
                      value={store.vitals.temperature || ''}
                      onChange={(e) =>
                        store.setVitals({ temperature: parseFloat(e.target.value) || undefined })
                      }
                      placeholder="98.6"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-slate-600 mb-1">Systolic BP (mmHg)</label>
                    <input
                      type="number"
                      min="0"
                      className="w-full px-3 py-2.5 bg-white border border-slate-300 text-slate-900 rounded-lg focus:border-teal-600 focus:outline-none text-sm"
                      value={store.vitals.bloodPressureSys || ''}
                      onChange={(e) =>
                        store.setVitals({
                          bloodPressureSys: parseInt(e.target.value, 10) || undefined,
                        })
                      }
                      placeholder="120"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-slate-600 mb-1">Diastolic BP (mmHg)</label>
                    <input
                      type="number"
                      min="0"
                      className="w-full px-3 py-2.5 bg-white border border-slate-300 text-slate-900 rounded-lg focus:border-teal-600 focus:outline-none text-sm"
                      value={store.vitals.bloodPressureDia || ''}
                      onChange={(e) =>
                        store.setVitals({
                          bloodPressureDia: parseInt(e.target.value, 10) || undefined,
                        })
                      }
                      placeholder="80"
                    />
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* STEP 3 */}
          {stepName === 'environmental' && (
            <div className="space-y-6">
              <div className="border-b border-slate-200 pb-4">
                <h2 className="text-xl font-bold text-slate-900">
                  Environmental Context, Reports & Clinician Review
                </h2>
                <p className="text-slate-500 text-sm mt-1">
                  Attach lab reports and choose whether to share this assessment with a licensed practitioner.
                </p>
              </div>

              <div className="grid md:grid-cols-2 gap-4">
                <div className="md:col-span-2">
                  <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600 mb-1.5">
                    Recent Travel History (Last 30 days)
                  </label>
                  <input
                    type="text"
                    className="w-full px-3.5 py-2.5 bg-white border border-slate-300 text-slate-900 rounded-xl focus:border-teal-600 focus:outline-none text-sm"
                    value={store.travelHistory}
                    onChange={(e) => store.setEnvironmental('travelHistory', e.target.value)}
                    placeholder="Example: Returned from coastal region last week"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600 mb-1.5">
                    Pregnancy or Nursing Status
                  </label>
                  <input
                    type="text"
                    className="w-full px-3.5 py-2.5 bg-white border border-slate-300 text-slate-900 rounded-xl focus:border-teal-600 focus:outline-none text-sm"
                    value={store.pregnancyNursing}
                    onChange={(e) => store.setEnvironmental('pregnancyNursing', e.target.value)}
                    placeholder="Example: 2nd Trimester, Nursing, or N/A"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600 mb-1.5">
                    Recent Infectious Exposure
                  </label>
                  <input
                    type="text"
                    className="w-full px-3.5 py-2.5 bg-white border border-slate-300 text-slate-900 rounded-xl focus:border-teal-600 focus:outline-none text-sm"
                    value={store.exposure}
                    onChange={(e) => store.setEnvironmental('exposure', e.target.value)}
                    placeholder="Example: Household contact with viral fever"
                  />
                </div>
              </div>

              {/* Reports Upload */}
              <div className="pt-4 border-t border-slate-200">
                <label className="block text-sm font-semibold text-slate-800 mb-3">
                  Attach Medical Reports (Optional)
                </label>
                <div className="border-2 border-dashed border-slate-300 rounded-xl p-6 text-center hover:border-teal-500 transition bg-slate-50 space-y-3">
                  <div className="w-10 h-10 rounded-full bg-teal-50 text-teal-700 mx-auto flex items-center justify-center">
                    <FileText className="w-5 h-5" />
                  </div>
                  <div className="text-slate-900 font-semibold text-sm">
                    Upload Lab Results, Prescriptions or Scans
                  </div>
                  <p className="text-xs text-slate-500">PDF, JPEG, PNG (Max 5 MB per file)</p>
                  <input
                    type="file"
                    multiple
                    accept=".pdf,image/*"
                    className="hidden"
                    id="file-upload"
                    onChange={handleFileChange}
                  />
                  <label
                    htmlFor="file-upload"
                    className="px-4 py-2 bg-white border border-slate-300 text-slate-800 rounded-lg cursor-pointer hover:bg-slate-100 inline-flex items-center gap-2 font-semibold text-xs transition-colors"
                  >
                    <Upload className="w-3.5 h-3.5" /> Browse Files
                  </label>
                </div>

                {attachedFiles.length > 0 && (
                  <div className="space-y-2 mt-4">
                    {attachedFiles.map((file, idx) => (
                      <div
                        key={idx}
                        className="flex justify-between items-center p-3 bg-white border border-slate-200 rounded-lg text-sm"
                      >
                        <div className="flex items-center gap-2.5 truncate">
                          <Paperclip className="w-4 h-4 text-teal-700 shrink-0" />
                          <span className="text-slate-900 font-medium truncate">{file.name}</span>
                          <span className="text-slate-500 text-xs shrink-0 font-mono">
                            {(file.size / 1024).toFixed(1)} KB
                          </span>
                        </div>
                        <button
                          type="button"
                          onClick={() => removeFile(idx)}
                          className="text-rose-600 hover:text-rose-800 text-xs font-semibold px-2 py-1"
                        >
                          Remove
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Linkage 1: Optional Practitioner Sharing Preference */}
              <div className="pt-4 border-t border-slate-200">
                <div className="bg-teal-50/70 border border-teal-200 rounded-xl p-4 space-y-3">
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex items-start gap-3">
                      <div className="p-2 rounded-lg bg-teal-100 text-teal-800 mt-0.5">
                        <Stethoscope className="w-4 h-4" />
                      </div>
                      <div>
                        <h3 className="text-sm font-bold text-slate-900">
                          Share with a Licensed Practitioner for Review (Optional)
                        </h3>
                        <p className="text-xs text-slate-600 mt-0.5">
                          Choose whether your assessment is queued in the Practitioner portal for clinical evaluation and optional prescription, or kept private for personal triage guidance only.
                        </p>
                      </div>
                    </div>
                    <label className="inline-flex items-center cursor-pointer shrink-0 mt-1">
                      <input
                        type="checkbox"
                        checked={shareWithPractitioner}
                        onChange={(e) => setShareWithPractitioner(e.target.checked)}
                        className="w-5 h-5 rounded border-slate-300 text-teal-700 focus:ring-teal-600"
                      />
                    </label>
                  </div>
                  <div className="flex items-center gap-2 text-xs font-medium text-teal-800">
                    <ShieldCheck className="w-4 h-4 shrink-0" />
                    <span>
                      {shareWithPractitioner
                        ? 'Enabled: This assessment will appear in the Practitioner Case Queue for review.'
                        : 'Private mode: Practitioners will not see this assessment unless you enable sharing later.'}
                    </span>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Navigation Footer */}
      <div className="fixed bottom-0 left-0 right-0 bg-white/95 backdrop-blur border-t border-slate-200 px-6 md:px-12 py-3.5 flex justify-between items-center z-40">
        <button
          type="button"
          onClick={handleBack}
          disabled={currentStep === 0 || isSubmitting}
          className={`inline-flex items-center gap-2 px-4 py-2.5 rounded-xl font-semibold text-sm transition-colors ${
            currentStep === 0 || isSubmitting
              ? 'text-slate-300 cursor-not-allowed'
              : 'text-slate-700 hover:bg-slate-100 border border-slate-200'
          }`}
        >
          <ArrowLeft className="w-4 h-4" /> Back
        </button>

        <button
          type="button"
          onClick={handleNext}
          disabled={isSubmitting || (stepName === 'clinical_context' && !store.reason.trim())}
          className={`inline-flex items-center gap-2 px-6 py-2.5 rounded-xl font-semibold text-sm transition-colors ${
            isSubmitting || (stepName === 'clinical_context' && !store.reason.trim())
              ? 'bg-slate-200 text-slate-400 cursor-not-allowed'
              : 'bg-teal-700 text-white hover:bg-teal-800 shadow-sm'
          }`}
        >
          {isSubmitting
            ? 'Analyzing Assessment...'
            : currentStep === STEPS.length - 1
              ? 'Submit Assessment'
              : 'Next Step'}
          {!isSubmitting && <ArrowRight className="w-4 h-4" />}
        </button>
      </div>
    </div>
  );
}
