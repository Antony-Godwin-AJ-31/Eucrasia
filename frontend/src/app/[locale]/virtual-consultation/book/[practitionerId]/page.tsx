"use client";
import React, { useEffect, useState } from "react";
import { useParams, useSearchParams, useRouter } from "next/navigation";
import { PageTransition } from "@/components/motion/PageTransition";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { useIntakeStore } from "@/stores/intakeStore";
import { getBooking, createBooking, BookingResponse, listPublicPractitioners, PractitionerPublicProfile } from "@/lib/api/bookings";

export default function BookingPage() {
  const params = useParams();
  const locale = (params?.locale as string) || "en";
  const searchParams = useSearchParams();
  const router = useRouter();

  const practitionerId = params?.practitionerId as string;
  const urlConsultationId = searchParams?.get("consultationId");
  const storeConsultationId = useIntakeStore((state) => state.consultationId);
  const consultationId = urlConsultationId || storeConsultationId;
  const aiResult = useIntakeStore((state) => state.aiResult);
  
  const [practitioner, setPractitioner] = useState<PractitionerPublicProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const [patientName, setPatientName] = useState("");
  const [patientPhone, setPatientPhone] = useState("");
  const [patientEmail, setPatientEmail] = useState("");
  const [mode, setMode] = useState("Video Call");
  const [isWhatsapp, setIsWhatsapp] = useState(false);

  useEffect(() => {
    const fetchPractitioner = async () => {
      try {
        // This is a bit inefficient since we get all practitioners, but there's no public get practitioner by id yet.
        const all = await listPublicPractitioners();
        const found = all.find(p => p.id === practitionerId);
        if (found) setPractitioner(found);
        else setError("Practitioner not found.");
      } catch (err) {
        setError("Failed to load practitioner profile.");
      } finally {
        setLoading(false);
      }
    };
    if (practitionerId) fetchPractitioner();
  }, [practitionerId]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!patientName) {
      setError("Patient name is required");
      return;
    }
    if (!patientPhone && !patientEmail) {
      setError("Either phone number or email is required");
      return;
    }
    
    setSubmitting(true);
    setError("");

    try {
      const payload = {
        practitioner_id: practitionerId,
        consultation_id: consultationId || undefined,
        patient_name: patientName,
        patient_phone: patientPhone || undefined,
        patient_email: patientEmail || undefined,
        consultation_mode: mode,
        assessment_summary: aiResult?.aiAssessment || undefined
      };
      const res = await createBooking(payload);
      router.push(`/${locale}/virtual-consultation/booking/${res.id}`);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to create booking");
      setSubmitting(false);
    }
  };

  if (loading) return <div className="p-12 text-center text-white">Loading...</div>;
  if (!practitioner) return <div className="p-12 text-center text-white">{error}</div>;

  return (
    <PageTransition>
      <div className="flex-1 w-full max-w-6xl mx-auto px-4 py-8">
        <h1 className="text-3xl font-bold text-white mb-8">Confirm Your Booking</h1>
        
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Left Section: Practitioner Summary */}
          <div className="lg:col-span-1 space-y-6">
            <div className="bg-pb-900 border border-border-subtle rounded-3xl p-6">
              <div className="flex items-center gap-4 mb-4">
                <div className="w-16 h-16 rounded-full bg-ga-400/20 text-ga-400 flex items-center justify-center font-bold text-2xl border border-ga-400/30">
                  {practitioner.profile_picture_url ? <img src={practitioner.profile_picture_url} alt="Profile" className="w-full h-full rounded-full object-cover" /> : practitioner.full_name.charAt(0)}
                </div>
                <div>
                  <h3 className="text-white font-bold text-xl">{practitioner.full_name}</h3>
                  <p className="text-text-secondary">{practitioner.specialty}</p>
                </div>
              </div>
              
              <div className="space-y-4 pt-4 border-t border-border-subtle text-sm">
                <div className="flex justify-between">
                  <span className="text-text-muted">Fee</span>
                  <span className="text-white font-bold">{practitioner.consultation_fee === 0 ? "Free" : `₹${practitioner.consultation_fee}`}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-text-muted">Rating</span>
                  <span className="text-white">{practitioner.avg_rating.toFixed(1)} / 5 ({practitioner.total_reviews})</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-text-muted">Languages</span>
                  <span className="text-white truncate w-32 text-right">{practitioner.languages || 'English'}</span>
                </div>
              </div>
              
              {practitioner.bio && (
                <div className="mt-4 pt-4 border-t border-border-subtle">
                  <p className="text-text-secondary text-sm italic">"{practitioner.bio}"</p>
                </div>
              )}
            </div>
            
            <Button variant="ghost" className="w-full" onClick={() => router.back()}>← Back to Browse</Button>
          </div>
          
          {/* Right Section: Booking Form */}
          <div className="lg:col-span-2">
            <div className="bg-pb-900 border border-border-subtle rounded-3xl p-6 md:p-8">
              <h2 className="text-xl font-bold text-white mb-6">Patient Details</h2>
              
              {error && (
                <div className="mb-6 p-4 bg-red-900/30 border border-red-500/50 rounded-xl text-red-400 text-sm">
                  {error}
                </div>
              )}
              
              <form onSubmit={handleSubmit} className="space-y-6">
                <Input 
                  label="Patient Name" 
                  value={patientName} 
                  onChange={(e) => setPatientName(e.target.value)} 
                  placeholder="Enter your full name" 
                  required 
                />
                
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <Input 
                    label="Phone Number" 
                    type="tel"
                    value={patientPhone} 
                    onChange={(e) => setPatientPhone(e.target.value)} 
                    placeholder="+91 " 
                  />
                  <Input 
                    label="Email Address" 
                    type="email"
                    value={patientEmail} 
                    onChange={(e) => setPatientEmail(e.target.value)} 
                    placeholder="your@email.com" 
                  />
                </div>
                <p className="text-xs text-text-muted -mt-4">* Provide at least one contact method to receive the consultation link.</p>
                
                <div className="space-y-2">
                  <label className="text-sm font-medium text-text-primary block">Consultation Mode</label>
                  <div className="flex gap-4">
                    <button 
                      type="button"
                      className={`flex-1 py-3 px-4 rounded-xl border flex items-center justify-center gap-2 transition-colors ${mode === 'Video Call' ? 'bg-ga-400/20 border-ga-400 text-white' : 'bg-[#070B22] border-border-subtle text-text-secondary hover:border-ga-400/50'}`}
                      onClick={() => setMode('Video Call')}
                      disabled={!practitioner.consultation_modes?.includes('Video')}
                    >
                      Video Call
                    </button>
                    <button 
                      type="button"
                      className={`flex-1 py-3 px-4 rounded-xl border flex items-center justify-center gap-2 transition-colors ${mode === 'Phone Call' ? 'bg-ga-400/20 border-ga-400 text-white' : 'bg-[#070B22] border-border-subtle text-text-secondary hover:border-ga-400/50'}`}
                      onClick={() => setMode('Phone Call')}
                      disabled={!practitioner.consultation_modes?.includes('Phone')}
                    >
                      Phone Call
                    </button>
                  </div>
                </div>

                {patientPhone && (
                  <div className="flex items-center gap-3 bg-[#070B22] p-4 rounded-xl border border-border-subtle">
                    <input 
                      type="checkbox" 
                      id="whatsapp"
                      checked={isWhatsapp}
                      onChange={(e) => setIsWhatsapp(e.target.checked)}
                      className="w-5 h-5 accent-ga-400"
                    />
                    <label htmlFor="whatsapp" className="text-sm text-white cursor-pointer flex-1">
                      Send meeting link and updates to my WhatsApp
                    </label>
                  </div>
                )}
                
                {aiResult?.aiAssessment && (
                  <div className="space-y-2">
                    <label className="text-sm font-medium text-text-primary block">AI Health Assessment Included</label>
                    <textarea 
                      className="w-full bg-[#070B22] border border-border-subtle rounded-xl p-3 text-sm text-text-secondary h-32 focus:outline-none"
                      readOnly
                      value={(() => {
                        try {
                          return JSON.parse(aiResult.aiAssessment).summary;
                        } catch {
                          return aiResult.aiAssessment;
                        }
                      })()}
                    />
                    <p className="text-xs text-text-muted">This encrypted summary will be shared with the practitioner.</p>
                  </div>
                )}
                
                <div className="pt-6 border-t border-border-subtle">
                  <Button type="submit" variant="primary" size="lg" className="w-full" isLoading={submitting}>
                    Confirm Booking
                  </Button>
                  <p className="text-center text-xs text-text-muted mt-4">
                    By confirming, you agree to Eucrasia's terms of service and telehealth consent policies.
                  </p>
                </div>
              </form>
            </div>
          </div>
        </div>
      </div>
    </PageTransition>
  );
}
