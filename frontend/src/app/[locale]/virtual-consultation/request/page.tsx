"use client";
import React, { useState } from 'react';
import { useRouter, useParams } from 'next/navigation';
import { PageTransition } from '@/components/motion/PageTransition';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { useIntakeStore } from '@/stores/intakeStore';
import { createVirtualConsultationRequest } from '@/lib/api/virtualConsultations';
import { PHYSICAL_SPECIALTIES, MENTAL_SPECIALTIES, recommendSpecialtyFromKeywords, Specialty } from '@/lib/data/specialties';

const TIME_WINDOWS = [
  { id: 'immediate', label: 'Immediate', description: 'Earliest available', icon: 'ASAP' },
  { id: 'morning', label: 'Morning', description: '8 AM - 12 PM', icon: 'AM' },
  { id: 'afternoon', label: 'Afternoon', description: '12 PM - 5 PM', icon: 'PM' },
  { id: 'evening', label: 'Evening', description: '5 PM - 9 PM', icon: 'EVE' },
];

export default function VirtualConsultationRequestPage() {
  const router = useRouter();
  const params = useParams();
  const locale = (params?.locale as string) || 'en';

  const consultationId = useIntakeStore((s) => s.consultationId);
  const aiResult = useIntakeStore((s) => s.aiResult);

  const aiRecommended = aiResult?.aiAssessment
    ? recommendSpecialtyFromKeywords(aiResult.aiAssessment)
    : null;

  const [selectedSpecialty, setSelectedSpecialty] = useState<Specialty | null>(aiRecommended);
  const [timeWindow, setTimeWindow] = useState<string>('immediate');
  const [preferredDate, setPreferredDate] = useState<string>('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState('');

  const filteredPhysical = PHYSICAL_SPECIALTIES.filter(s =>
    !search || s.label.toLowerCase().includes(search.toLowerCase()) || s.description.toLowerCase().includes(search.toLowerCase())
  );
  const filteredMental = MENTAL_SPECIALTIES.filter(s =>
    !search || s.label.toLowerCase().includes(search.toLowerCase()) || s.description.toLowerCase().includes(search.toLowerCase())
  );

  const handleSubmit = async () => {
    if (!selectedSpecialty) { setError('Please select a specialty.'); return; }
    if (!consultationId) { setError('No active consultation found. Please complete an assessment first.'); return; }
    setIsSubmitting(true);
    setError(null);
    try {
      const urgency = (aiResult as any)?.urgency || 'routine';
      const req = await createVirtualConsultationRequest({
        consultation_id: consultationId,
        requested_specialty: selectedSpecialty.label,
        ai_recommended_specialty: aiRecommended?.label,
        preferred_date: preferredDate || undefined,
        preferred_time_window: timeWindow,
        assessment_summary: aiResult?.aiAssessment,
        urgency_level: urgency,
      });
      router.push(`/${locale}/virtual-consultation/status/${req.id}`);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to submit request. Please try again.');
    } finally {
      setIsSubmitting(false);
    }
  };

  if (!consultationId) {
    return (
      <PageTransition>
        <div className="flex-1 w-full p-6 md:p-12 max-w-4xl mx-auto">
          <div className="bg-pb-900 border border-border-subtle rounded-3xl p-8 text-center space-y-4">
            <h2 className="text-xl font-bold text-white">No Assessment Found</h2>
            <p className="text-text-secondary text-sm">Please complete a symptom assessment before requesting a virtual consultation.</p>
            <Button variant="primary" onClick={() => router.push(`/${locale}/assessment`)}>Start Assessment</Button>
          </div>
        </div>
      </PageTransition>
    );
  }

  return (
    <PageTransition>
      <div className="flex-1 w-full p-4 md:p-8 max-w-4xl mx-auto space-y-6">
        
        {/* Header */}
        <div className="space-y-1">
          <div className="flex items-center gap-2 text-text-muted text-sm cursor-pointer" onClick={() => router.back()}>
            <span>←</span><span>Back to Assessment</span>
          </div>
          <h1 className="text-2xl md:text-3xl font-bold text-white">Request Virtual Doctor</h1>
          <p className="text-text-secondary text-sm">Select a healthcare professional and your preferred consultation time.</p>
        </div>

        {/* AI Recommendation */}
        {aiRecommended && (
          <div className="bg-ga-400/10 border border-ga-400/30 rounded-2xl p-5 space-y-3">
            <div className="flex items-center gap-2">
              <span className="text-xs font-bold text-ga-400 uppercase">AI Recommendation</span>
            </div>
            <p className="text-sm text-text-secondary">Based on your symptoms and assessment, we recommend:</p>
            <button
              onClick={() => setSelectedSpecialty(aiRecommended)}
              className={`w-full flex items-center gap-4 p-4 rounded-xl border-2 transition-all text-left ${
                selectedSpecialty?.id === aiRecommended.id
                  ? 'border-ga-400 bg-ga-400/20'
                  : 'border-ga-400/40 hover:border-ga-400/80 bg-ga-400/5'
              }`}
            >
              <span className="text-sm font-mono font-bold px-2 py-1 rounded bg-white/10 text-white">{aiRecommended.icon}</span>
              <div className="flex-1">
                <div className="text-white font-bold">{aiRecommended.label}</div>
                <div className="text-text-muted text-xs">({aiRecommended.description})</div>
              </div>
              {selectedSpecialty?.id === aiRecommended.id && (
                <span className="text-ga-400 text-xs font-bold">SELECTED</span>
              )}
            </button>
          </div>
        )}

        {/* Search */}
        <div>
          <input
            type="text"
            placeholder="Search specialties..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full bg-[#070B22] border border-pb-700 p-3 rounded-xl text-white placeholder:text-text-muted text-sm focus:border-ga-400 focus:outline-none"
          />
        </div>

        {/* Physical Health Specialties */}
        <div className="bg-pb-900 border border-border-subtle rounded-3xl p-6 space-y-4">
          <div className="flex items-center gap-2 border-b border-border-subtle pb-3">
            <h2 className="text-base font-bold text-white">Physical Health Specialists</h2>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {filteredPhysical.map((specialty) => (
              <button
                key={specialty.id}
                onClick={() => setSelectedSpecialty(specialty)}
                className={`flex items-center gap-3 p-3 rounded-xl border text-left transition-all ${
                  selectedSpecialty?.id === specialty.id
                    ? 'border-ga-400 bg-ga-400/15'
                    : 'border-border-subtle hover:border-ga-400/40 bg-[#070B22]/60'
                }`}
              >
                <span className="text-xs font-mono font-bold px-2 py-1 rounded bg-white/10 text-white flex-shrink-0">{specialty.icon}</span>
                <div className="flex-1 min-w-0">
                  <div className="text-white text-sm font-medium truncate">{specialty.label}</div>
                  <div className="text-text-muted text-xs">({specialty.description})</div>
                </div>
                {selectedSpecialty?.id === specialty.id && (
                  <span className="text-ga-400 text-xs font-bold flex-shrink-0">OK</span>
                )}
              </button>
            ))}
          </div>
        </div>

        {/* Mental Health Professionals */}
        <div className="bg-pb-900 border border-border-subtle rounded-3xl p-6 space-y-4">
          <div className="flex items-center gap-2 border-b border-border-subtle pb-3">
            <h2 className="text-base font-bold text-white">Mental Health Professionals</h2>
            <Badge variant="info">Confidential</Badge>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {filteredMental.map((specialty) => (
              <button
                key={specialty.id}
                onClick={() => setSelectedSpecialty(specialty)}
                className={`flex items-center gap-3 p-3 rounded-xl border text-left transition-all ${
                  selectedSpecialty?.id === specialty.id
                    ? 'border-ga-400 bg-ga-400/15'
                    : 'border-border-subtle hover:border-ga-400/40 bg-[#070B22]/60'
                }`}
              >
                <span className="text-xs font-mono font-bold px-2 py-1 rounded bg-white/10 text-white flex-shrink-0">{specialty.icon}</span>
                <div className="flex-1 min-w-0">
                  <div className="text-white text-sm font-medium truncate">{specialty.label}</div>
                  <div className="text-text-muted text-xs">({specialty.description})</div>
                </div>
                {selectedSpecialty?.id === specialty.id && (
                  <span className="text-ga-400 text-xs font-bold flex-shrink-0">OK</span>
                )}
              </button>
            ))}
          </div>
        </div>

        {/* Time Window Selection */}
        <div className="bg-pb-900 border border-border-subtle rounded-3xl p-6 space-y-4">
          <div className="flex items-center gap-2 border-b border-border-subtle pb-3">
            <h2 className="text-base font-bold text-white">Preferred Consultation Time</h2>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {TIME_WINDOWS.map((tw) => (
              <button
                key={tw.id}
                onClick={() => setTimeWindow(tw.id)}
                className={`flex flex-col items-center gap-1 p-4 rounded-xl border text-center transition-all ${
                  timeWindow === tw.id
                    ? 'border-ga-400 bg-ga-400/15'
                    : 'border-border-subtle hover:border-ga-400/40 bg-[#070B22]/60'
                }`}
              >
                <span className="text-2xl">{tw.icon}</span>
                <div className="text-white text-sm font-medium">{tw.label}</div>
                <div className="text-text-muted text-xs">{tw.description}</div>
              </button>
            ))}
          </div>
          {timeWindow !== 'immediate' && (
            <div>
              <label className="block text-xs font-bold text-text-secondary uppercase mb-2">Preferred Date (Optional)</label>
              <input
                type="date"
                value={preferredDate}
                onChange={(e) => setPreferredDate(e.target.value)}
                min={new Date().toISOString().split('T')[0]}
                className="bg-[#070B22] border border-pb-700 p-3 rounded-xl text-white text-sm focus:border-ga-400 focus:outline-none w-full sm:w-auto"
              />
            </div>
          )}
        </div>

        {/* Selection Summary + Submit */}
        <div className="bg-pb-900 border border-border-subtle rounded-2xl p-5 space-y-4">
          {selectedSpecialty ? (
            <div className="flex items-center gap-3">
              <span className="text-2xl">{selectedSpecialty.icon}</span>
              <div>
                <div className="text-white font-bold">{selectedSpecialty.label}</div>
                <div className="text-text-muted text-xs">({selectedSpecialty.description}) · {TIME_WINDOWS.find(t => t.id === timeWindow)?.label} consultation</div>
              </div>
            </div>
          ) : (
            <p className="text-text-muted text-sm">No specialty selected yet. Please choose above.</p>
          )}
          {error && <p className="text-red-400 text-sm">{error}</p>}
          <div className="flex flex-wrap gap-3 justify-between">
            <Button variant="secondary" onClick={() => router.back()}>← Cancel</Button>
            <Button
              variant="primary"
              onClick={handleSubmit}
              disabled={!selectedSpecialty || isSubmitting}
              isLoading={isSubmitting}
            >
              {isSubmitting ? 'Submitting Request...' : 'Request Virtual Doctor →'}
            </Button>
          </div>
        </div>

      </div>
    </PageTransition>
  );
}
