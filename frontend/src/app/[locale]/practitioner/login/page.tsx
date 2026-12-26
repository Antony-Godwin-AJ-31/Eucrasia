"use client";
import React, { useState } from "react";
import { useTranslations } from "next-intl";
import { useRouter, useParams } from "next/navigation";
import { useAuth } from "@/lib/auth/useAuth";
import { useToast } from "@/lib/hooks/useToast";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { PageTransition } from "@/components/motion/PageTransition";
import { login, getMe, requestOtp, verifyOtp, googleLogin } from "@/lib/api/auth";
import Link from "next/link";
import { Mail, KeyRound, ArrowRight } from "lucide-react";
import { GoogleLogin } from "@react-oauth/google";

export default function PractitionerLoginPage() {
  const t = useTranslations("practitioner");
  const [authMode, setAuthMode] = useState<"otp" | "password">("otp");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [otp, setOtp] = useState("");
  const [otpSent, setOtpSent] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  
  const { setAuth } = useAuth();
  const { toast } = useToast();
  const router = useRouter();
  const params = useParams();
  const locale = (params?.locale as string) || "en";

  const handleGoogleSuccess = async (credentialResponse: any) => {
    setIsLoading(true);
    try {
      if (!credentialResponse?.credential) {
        throw new Error("No Google credential returned");
      }
      const response = await googleLogin(credentialResponse.credential, "practitioner");
      setAuth(
        { id: "pending", name: "Practitioner", email: "google-user@eucrasia.app", role: "practitioner" },
        response.access_token
      );

      try {
        const me = await getMe();
        setAuth(
          { id: String(me.id), name: me.full_name, email: me.email, role: me.role || "practitioner" },
          response.access_token
        );
      } catch {
        // fallback
      }

      toast({ message: "Google sign-in successful", variant: "success" });
      router.push(`/${locale}/practitioner/dashboard`);
    } catch (err: any) {
      const detail = err.response?.data?.detail || "Google Login failed";
      toast({ message: detail, variant: "error" });
    } finally {
      setIsLoading(false);
    }
  };

  const handleRequestOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email) {
      toast({ message: "Please enter your email", variant: "error" });
      return;
    }
    setIsLoading(true);
    try {
      await requestOtp(email.trim().toLowerCase(), "practitioner");
      setOtpSent(true);
      toast({ message: `Verification OTP sent to ${email.trim().toLowerCase()}`, variant: "success" });
    } catch (err: any) {
      const detail = err.response?.data?.detail || "Failed to send OTP email";
      toast({ message: detail, variant: "error" });
    } finally {
      setIsLoading(false);
    }
  };

  const handleVerifyOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!otp) {
      toast({ message: "Please enter the 6-digit OTP", variant: "error" });
      return;
    }
    setIsLoading(true);
    try {
      const response = await verifyOtp(email.trim().toLowerCase(), otp.trim(), "practitioner");
      setAuth(
        { id: "pending", name: "Practitioner", email: email.trim().toLowerCase(), role: "practitioner" },
        response.access_token
      );

      try {
        const me = await getMe();
        setAuth(
          { id: String(me.id), name: me.full_name, email: me.email, role: me.role || "practitioner" },
          response.access_token
        );
      } catch {
        // fallback
      }

      toast({ message: "Login successful", variant: "success" });
      router.push(`/${locale}/practitioner/dashboard`);
    } catch (err: any) {
      const detail = err.response?.data?.detail || "Invalid OTP";
      toast({ message: detail, variant: "error" });
    } finally {
      setIsLoading(false);
    }
  };

  const handlePasswordLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password) {
      toast({ message: "Please fill in all fields", variant: "error" });
      return;
    }
    setIsLoading(true);
    try {
      const response = await login({ email: email.trim().toLowerCase(), password });
      setAuth(
        { id: "pending", name: "Practitioner", email: email.trim().toLowerCase(), role: "practitioner" },
        response.access_token
      );

      try {
        const me = await getMe();
        setAuth(
          { id: String(me.id), name: me.full_name, email: me.email, role: me.role || "practitioner" },
          response.access_token
        );
      } catch {
        // fallback
      }

      toast({ message: t("login_success") || "Login successful", variant: "success" });
      router.push(`/${locale}/practitioner/dashboard`);
    } catch (err: any) {
      let detail = err.response?.data?.detail;
      if (typeof detail !== 'string') detail = JSON.stringify(detail);
      toast({ message: detail || t("login_error") || "Login failed", variant: "error" });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <PageTransition>
      <div className="flex-1 w-full bg-pb-900 flex min-h-[85vh]">
        <div className="hidden lg:flex flex-1 flex-col justify-center px-12 xl:px-24 border-r border-border-subtle relative overflow-hidden">
          <div className="absolute inset-0 bg-pb-800 opacity-50 z-0" />
          <div className="relative z-10 max-w-md">
            <h1 className="text-4xl font-bold text-white mb-6">Practitioner Portal</h1>
            <p className="text-xl text-text-secondary mb-8">Access your dashboard to review patient assessments and alerts securely.</p>
            <div className="flex items-center gap-3">
              <svg className="w-5 h-5 text-ga-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
              </svg>
              <span className="text-sm font-medium text-text-primary">Authenticated Clinician Portal</span>
            </div>
          </div>
        </div>

        <div className="flex-1 flex flex-col justify-center px-6 md:px-12 xl:px-24">
          <div className="w-full max-w-md mx-auto">
            <div className="text-center lg:text-left mb-8">
              <h2 className="text-3xl font-bold text-white mb-2">Practitioner Sign In</h2>
              <p className="text-text-secondary">Passwordless Gmail OTP verification</p>
            </div>

            {/* Google Sign In Direct Option */}
            <div className="mb-6 flex flex-col items-center">
              <GoogleLogin
                onSuccess={handleGoogleSuccess}
                onError={() => toast({ message: "Google Sign-In failed or cancelled", variant: "error" })}
                theme="filled_blue"
                shape="pill"
                size="large"
                text="continue_with"
              />
              <div className="w-full relative mt-6">
                <div className="absolute inset-0 flex items-center">
                  <div className="w-full border-t border-slate-700"></div>
                </div>
                <div className="relative flex justify-center text-xs uppercase">
                  <span className="bg-pb-900 px-2 text-slate-400 font-medium">Or continue with</span>
                </div>
              </div>
            </div>

            {/* Mode Switcher Tabs */}
            <div className="flex bg-slate-800/80 p-1 rounded-xl mb-6 border border-slate-700">
              <button
                type="button"
                onClick={() => setAuthMode("otp")}
                className={`flex-1 py-2 text-sm font-semibold rounded-lg transition-colors flex items-center justify-center gap-2 ${
                  authMode === "otp" ? "bg-pb-600 text-white shadow" : "text-slate-400 hover:text-white"
                }`}
              >
                <Mail className="w-4 h-4" /> Gmail OTP (Fast)
              </button>
              <button
                type="button"
                onClick={() => setAuthMode("password")}
                className={`flex-1 py-2 text-sm font-semibold rounded-lg transition-colors flex items-center justify-center gap-2 ${
                  authMode === "password" ? "bg-pb-600 text-white shadow" : "text-slate-400 hover:text-white"
                }`}
              >
                <KeyRound className="w-4 h-4" /> Password
              </button>
            </div>

            {authMode === "otp" ? (
              !otpSent ? (
                <form onSubmit={handleRequestOtp} className="space-y-6">
                  <Input
                    label="Gmail / Email Address"
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="doctor@gmail.com"
                    required
                  />
                  <div className="pt-2">
                    <Button type="submit" className="w-full" size="lg" isLoading={isLoading}>
                      Send Login OTP
                    </Button>
                  </div>
                </form>
              ) : (
                <form onSubmit={handleVerifyOtp} className="space-y-6">
                  <div>
                    <label className="block text-sm font-medium text-slate-300 mb-1">
                      Enter 6-digit Code sent to <span className="text-pb-400 font-semibold">{email}</span>
                    </label>
                    <input
                      type="text"
                      maxLength={6}
                      value={otp}
                      onChange={(e) => setOtp(e.target.value.replace(/\D/g, ''))}
                      placeholder="123456"
                      className="w-full text-center text-3xl tracking-widest py-3 px-4 rounded-xl bg-slate-900 border border-slate-700 text-white font-mono focus:border-pb-500 focus:ring-1 focus:ring-pb-500 outline-none"
                      autoFocus
                      required
                    />
                    <p className="text-xs text-slate-400 mt-2">
                      New one-time code generated every time. Valid for 10 minutes.
                    </p>
                  </div>
                  <div className="pt-2 flex flex-col gap-3">
                    <Button type="submit" className="w-full" size="lg" isLoading={isLoading}>
                      Verify & Sign In <ArrowRight className="w-4 h-4 ml-1" />
                    </Button>
                    <button
                      type="button"
                      onClick={() => {
                        setOtpSent(false);
                        setOtp("");
                      }}
                      className="text-xs text-slate-400 hover:text-slate-200 transition-colors"
                    >
                      ← Change email or resend code
                    </button>
                  </div>
                </form>
              )
            ) : (
              <form onSubmit={handlePasswordLogin} className="space-y-6">
                <Input
                  label={t("email_label") || "Email"}
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="doctor@eucrasia.app"
                  required
                />
                <Input
                  label={t("password_label") || "Password"}
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="password"
                  required
                />
                <div className="pt-2">
                  <Button type="submit" className="w-full" size="lg" isLoading={isLoading}>
                    {t("login_cta") || "Sign In"}
                  </Button>
                </div>
              </form>
            )}

            <div className="mt-8 text-center text-sm text-text-secondary">
              {"Don't have an account? "}
              <Link href={`/${locale}/practitioner/register`} className="text-ga-500 hover:text-ga-400 font-medium">
                Join Eucrasia
              </Link>
            </div>
          </div>
        </div>
      </div>
    </PageTransition>
  );
}