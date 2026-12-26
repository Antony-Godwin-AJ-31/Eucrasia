'use client';

import React, { useState, useEffect } from 'react';
import { useTranslations } from 'next-intl';
import { useRouter, useParams } from 'next/navigation';
import { ClipboardCheck, Stethoscope, Clock, ArrowRight } from 'lucide-react';
import { useSessionStore } from '@/stores/sessionStore';
import { useToast } from '@/lib/hooks/useToast';
import { Button } from '@/components/ui/Button';

export default function AssessmentEntryPage() {
  const t = useTranslations('assessment');
  const router = useRouter();
  const params = useParams();
  const locale = (params?.locale as string) || 'en';
  const [isLoading, setIsLoading] = useState(false);
  const { initSession, isInitialized } = useSessionStore();
  const { toast } = useToast();

  useEffect(() => {
    if (isInitialized) {
      router.replace(`/${locale}/assessment/flow`);
    }
  }, [isInitialized, router, locale]);

  const handleStart = async () => {
    setIsLoading(true);
    try {
      await initSession();
      toast({ message: 'Clinical intake session ready', variant: 'success' });
      router.push(`/${locale}/assessment/flow`);
    } catch {
      toast({ message: 'Failed to initialize session', variant: 'error' });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center p-6 md:p-12">
      <div className="w-full max-w-4xl bg-white border border-slate-200 rounded-2xl p-8 md:p-10 shadow-sm flex flex-col md:flex-row items-center gap-8">
        <div className="flex-1 space-y-5">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-teal-700 mb-1">
              Structured Clinical Triage
            </p>
            <h1 className="text-3xl font-bold text-slate-900">{t('title')}</h1>
            <p className="text-slate-600 text-sm mt-2">{t('description')}</p>
          </div>

          <div className="space-y-3 text-sm text-slate-700">
            <div className="flex items-center gap-3">
              <ClipboardCheck className="w-4 h-4 text-teal-700 shrink-0" />
              <span>Private session with optional practitioner review toggle.</span>
            </div>
            <div className="flex items-center gap-3">
              <Stethoscope className="w-4 h-4 text-teal-700 shrink-0" />
              <span>Opt-in cases flow directly to licensed clinicians for care plans and optional prescriptions.</span>
            </div>
            <div className="flex items-center gap-3">
              <Clock className="w-4 h-4 text-teal-700 shrink-0" />
              <span>Complete your structured screening in under 5 minutes.</span>
            </div>
          </div>
        </div>

        <div className="flex-none w-full md:w-64 bg-slate-50 border border-slate-200 p-6 rounded-2xl text-center space-y-4">
          <div>
            <p className="text-slate-900 font-bold text-sm">Ready to begin?</p>
            <p className="text-slate-500 text-xs mt-0.5">{t('no_account_needed')}</p>
          </div>
          <Button
            size="lg"
            variant="primary"
            onClick={handleStart}
            isLoading={isLoading}
            className="w-full justify-center"
          >
            {t('start_cta')} <ArrowRight className="w-4 h-4 ml-1" />
          </Button>
        </div>
      </div>
    </div>
  );
}
