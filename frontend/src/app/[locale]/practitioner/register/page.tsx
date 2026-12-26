"use client";
import React, { useState } from "react";
import { useRouter, useParams } from "next/navigation";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { PageTransition } from "@/components/motion/PageTransition";
import { apiClient } from "@/lib/api/client";
import { login } from "@/lib/api/auth";
import { useAuth } from "@/lib/auth/useAuth";
import Link from "next/link";
import { motion, AnimatePresence } from "framer-motion";

const SPECIALTIES = [
  "General Practitioner","Cardiologist","Dermatologist","Neurologist","Orthopaedic Surgeon",
  "Paediatrician","Psychiatrist","Gynaecologist","Ophthalmologist","ENT Specialist",
  "Gastroenterologist","Urologist","Endocrinologist","Nephrologist","Pulmonologist"
];

const MEDICAL_COUNCILS = [
  "Medical Council of India (MCI / NMC)",
  "Tamil Nadu Medical Council (TNMC)",
  "Maharashtra Medical Council (MMC)",
  "Delhi Medical Council (DMC)",
  "Other State Medical Council"
];

const StepIndicator = ({ current, total }: { current: number; total: number }) => (
  <div className="flex items-center gap-2 mb-8">
    {Array.from({ length: total }).map((_, i) => (
      <React.Fragment key={i}>
        <div className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold transition-all duration-300 ${
          i < current ? "bg-ga-500 text-white" : i === current ? "bg-ga-400 text-white ring-2 ring-ga-300 ring-offset-2 ring-offset-pb-900" : "bg-pb-700 text-text-muted"
        }`}>
          {i < current ? (
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" /></svg>
          ) : i + 1}
        </div>
        {i < total - 1 && <div className={`flex-1 h-0.5 rounded transition-all duration-500 ${i < current ? "bg-ga-500" : "bg-pb-700"}`} />}
      </React.Fragment>
    ))}
  </div>
);

export default function PractitionerKYCPage() {
  const router = useRouter();
  const params = useParams();
  const locale = (params?.locale as string) || "en";
  const { setAuth } = useAuth();
  
  const [step, setStep] = useState(0);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);

  // Step 1: Account
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  // Step 2: Phone OTP
  const [phone, setPhone] = useState("");
  const [otpSent, setOtpSent] = useState(false);
  const [otp, setOtp] = useState("");

  // Step 3: Identity Verification
  const [country, setCountry] = useState("India");
  const [docType, setDocType] = useState("Aadhaar");
  const [docNumber, setDocNumber] = useState("");

  // Step 4: Professional Verification
  const [medicalCouncil, setMedicalCouncil] = useState("");
  const [mciNumber, setMciNumber] = useState("");
  const [specialty, setSpecialty] = useState("");
  const [degree, setDegree] = useState("");
  const [clinicName, setClinicName] = useState("");

  const STEP_TITLES = ["Create Account", "Phone Verification", "Identity Verification", "Professional Verification"];
  const STEP_SUBTITLES = [
    "Basic login credentials",
    "We will send a 6-digit OTP to your number",
    "Upload your government ID for liveness and OCR",
    "We will verify this against the national medical registry"
  ];

  const handleAccountSubmit = async () => {
    setIsLoading(true); setError("");
    try {
      try {
        await apiClient.post("/auth/register", { email: email.trim().toLowerCase(), password, full_name: fullName.trim() });
      } catch (err: any) {
        // ignore already registered if trying to log in
      }
      const loginData = await login({ email: email.trim().toLowerCase(), password });
      apiClient.defaults.headers.common["Authorization"] = `Bearer ${loginData.access_token}`;
      setAuth(
        { id: "pending", email: email.trim().toLowerCase(), name: fullName, role: "practitioner" }, 
        loginData.access_token
      );
      setStep(1);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Account creation failed");
    } finally {
      setIsLoading(false);
    }
  };

  const handleSendOTP = async () => {
    setIsLoading(true); setError("");
    try {
      await apiClient.post("/kyc/phone/send-otp", { phone_number: phone });
      setOtpSent(true);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to send OTP");
    } finally {
      setIsLoading(false);
    }
  };

  const handleVerifyOTP = async () => {
    setIsLoading(true); setError("");
    try {
      await apiClient.post("/kyc/phone/verify-otp", { phone_number: phone, otp });
      setStep(2);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Invalid OTP");
    } finally {
      setIsLoading(false);
    }
  };

  const handleIdentitySubmit = async () => {
    setIsLoading(true); setError("");
    try {
      await apiClient.post("/kyc/identity/verify", {
        country,
        document_type: docType,
        document_number: docNumber,
        document_image_base64: "mock_image_data",
        selfie_image_base64: "mock_selfie_data"
      });
      setStep(3);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Identity verification failed");
    } finally {
      setIsLoading(false);
    }
  };

  const handleProfessionalSubmit = async () => {
    setIsLoading(true); setError("");
    try {
      await apiClient.post("/kyc/professional/verify", {
        medical_council: medicalCouncil,
        registration_number: mciNumber,
        specialty,
        degree,
        clinic_name: clinicName
      });
      
      const { data } = await apiClient.get("/auth/me");
      const practData = data.practitioner || data;
      
      setAuth(
        {
          id: practData.id,
          email: practData.email,
          name: practData.full_name,
          role: practData.role,
          verification_status: "verified",
          onboarding_complete: true,
        },
        apiClient.defaults.headers.common["Authorization"] as string
      );

      setSuccess(true);
      setTimeout(() => router.push(`/${locale}/practitioner/dashboard`), 2000);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Professional verification failed");
    } finally {
      setIsLoading(false);
    }
  };

  if (success) {
    return (
      <div className="min-h-screen bg-pb-900 flex items-center justify-center">
        <motion.div initial={{ scale: 0.8, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} className="text-center space-y-4 max-w-sm px-6">
          <div className="w-20 h-20 bg-ga-500/20 rounded-full flex items-center justify-center mx-auto">
            <svg className="w-10 h-10 text-ga-500" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" /></svg>
          </div>
          <h2 className="text-2xl font-bold text-white">KYC Complete!</h2>
          <p className="text-text-secondary text-sm">Your identity and professional credentials have been successfully verified.</p>
        </motion.div>
      </div>
    );
  }

  return (
    <PageTransition>
      <div className="flex-1 w-full bg-pb-900 flex min-h-screen">
        <div className="flex-1 flex flex-col justify-center px-6 md:px-12 lg:px-14 py-10 overflow-y-auto">
          <div className="w-full max-w-lg mx-auto">
            <StepIndicator current={step} total={4} />
            <AnimatePresence mode="wait">
              <motion.div key={step} initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -20 }} transition={{ duration: 0.2 }}>
                <div className="mb-6">
                  <h2 className="text-2xl font-bold text-white">{STEP_TITLES[step]}</h2>
                  <p className="text-text-secondary text-sm mt-1">{STEP_SUBTITLES[step]}</p>
                </div>

                {/* STEP 1: Account */}
                {step === 0 && (
                  <div className="space-y-4">
                    <Input label="Full Name *" type="text" value={fullName} onChange={e => setFullName(e.target.value)} />
                    <Input label="Email Address *" type="email" value={email} onChange={e => setEmail(e.target.value)} />
                    <Input label="Password *" type="password" value={password} onChange={e => setPassword(e.target.value)} />
                    <Button className="w-full mt-4" size="lg" isLoading={isLoading} onClick={handleAccountSubmit}>Create Account →</Button>
                    <p className="text-center text-sm text-text-muted mt-4">Already registered? <Link href={`/${locale}/practitioner/login`} className="text-ga-400 hover:underline">Sign in</Link></p>
                  </div>
                )}

                {/* STEP 2: Phone */}
                {step === 1 && (
                  <div className="space-y-4">
                    {!otpSent ? (
                      <>
                        <Input label="Phone Number (E.164 format) *" type="tel" value={phone} onChange={e => setPhone(e.target.value)} placeholder="+919876543210" />
                        <Button className="w-full mt-4" size="lg" isLoading={isLoading} onClick={handleSendOTP}>Send OTP</Button>
                      </>
                    ) : (
                      <>
                        <div className="p-3 bg-blue-900/20 text-blue-300 text-sm rounded-xl">OTP sent to {phone}. Check the backend console output for the mock OTP!</div>
                        <Input label="Enter 6-digit OTP *" type="text" value={otp} onChange={e => setOtp(e.target.value)} maxLength={6} />
                        <Button className="w-full mt-4" size="lg" isLoading={isLoading} onClick={handleVerifyOTP}>Verify Phone →</Button>
                        <Button variant="ghost" className="w-full mt-2" onClick={() => setOtpSent(false)}>Change Number</Button>
                      </>
                    )}
                  </div>
                )}

                {/* STEP 3: Identity */}
                {step === 2 && (
                  <div className="space-y-4">
                    <div className="space-y-1">
                      <label className="text-sm font-medium text-text-primary">Country</label>
                      <select className="w-full bg-pb-800 border border-border-subtle p-3 rounded-xl text-white focus:outline-none" value={country} onChange={e => setCountry(e.target.value)}>
                        <option>India</option><option>USA</option><option>UK</option><option>UAE</option>
                      </select>
                    </div>
                    <div className="space-y-1">
                      <label className="text-sm font-medium text-text-primary">Document Type</label>
                      <select className="w-full bg-pb-800 border border-border-subtle p-3 rounded-xl text-white focus:outline-none" value={docType} onChange={e => setDocType(e.target.value)}>
                        {country === "India" ? <><option>Aadhaar</option><option>PAN</option><option>Passport</option></> : <option>Passport</option>}
                      </select>
                    </div>
                    <Input label="Document Number *" type="text" value={docNumber} onChange={e => setDocNumber(e.target.value)} />
                    <div className="p-4 border border-dashed border-border-subtle rounded-xl text-center text-sm text-text-muted cursor-pointer hover:bg-pb-800">
                      Upload Document Front (Verification File)
                    </div>
                    <div className="p-4 border border-dashed border-border-subtle rounded-xl text-center text-sm text-text-muted cursor-pointer hover:bg-pb-800">
                      Capture Live Verification Photo
                    </div>
                    <Button className="w-full mt-4" size="lg" isLoading={isLoading} onClick={handleIdentitySubmit}>Verify Identity →</Button>
                  </div>
                )}

                {/* STEP 4: Professional */}
                {step === 3 && (
                  <div className="space-y-4">
                    <div className="space-y-1">
                      <label className="text-sm font-medium text-text-primary">Medical Council *</label>
                      <select className="w-full bg-pb-800 border border-border-subtle p-3 rounded-xl text-white focus:outline-none" value={medicalCouncil} onChange={e => setMedicalCouncil(e.target.value)}>
                        <option value="">Select</option>
                        {MEDICAL_COUNCILS.map(c => <option key={c} value={c}>{c}</option>)}
                      </select>
                    </div>
                    <Input label="Registration Number *" type="text" value={mciNumber} onChange={e => setMciNumber(e.target.value)} placeholder="e.g. TN-12345" />
                    
                    <div className="space-y-1">
                      <label className="text-sm font-medium text-text-primary">Specialty *</label>
                      <select className="w-full bg-pb-800 border border-border-subtle p-3 rounded-xl text-white focus:outline-none" value={specialty} onChange={e => setSpecialty(e.target.value)}>
                        <option value="">Select</option>
                        {SPECIALTIES.map(s => <option key={s} value={s}>{s}</option>)}
                      </select>
                    </div>
                    
                    <Input label="Degree (e.g., MBBS, MD) *" type="text" value={degree} onChange={e => setDegree(e.target.value)} />
                    <Input label="Clinic Name" type="text" value={clinicName} onChange={e => setClinicName(e.target.value)} />

                    <Button className="w-full mt-4" size="lg" isLoading={isLoading} onClick={handleProfessionalSubmit}>Verify Professional Status</Button>
                  </div>
                )}

                {error && (
                  <div className="mt-4 p-3 rounded-xl bg-red-900/30 border border-red-500/30 text-red-300 text-sm">
                    {error}
                  </div>
                )}
              </motion.div>
            </AnimatePresence>
          </div>
        </div>
      </div>
    </PageTransition>
  );
}