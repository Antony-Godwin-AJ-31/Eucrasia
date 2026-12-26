import React from 'react';
import { useTranslations } from 'next-intl';
import { SafetyState } from '@/types/patient';
import { useRouter, useParams } from 'next/navigation';
import { AlertTriangle, PhoneCall, MapPin } from 'lucide-react';

interface EmergencyScreenProps {
  type: SafetyState;
}

export default function EmergencyScreen({ type }: EmergencyScreenProps) {
  const t = useTranslations('emergency');
  const router = useRouter();
  const params = useParams();
  const locale = (params?.locale as string) || 'en';

  if (type === 'NORMAL') return null;

  const isCrisis = type === 'CRISIS';

  return (
    <div className={`fixed inset-0 z-50 flex items-center justify-center p-6 ${isCrisis ? 'bg-red-700' : 'bg-amber-700'} text-white`}>
      <div className="max-w-xl w-full text-center space-y-6 bg-white/10 p-8 rounded-2xl border border-white/20 backdrop-blur-sm">
        <div className="w-16 h-16 mx-auto rounded-full bg-white/20 flex items-center justify-center">
          <AlertTriangle className="w-9 h-9 text-white" />
        </div>

        <h1 className="text-3xl md:text-4xl font-bold tracking-tight">
          {isCrisis ? (t('crisis_title') || 'Immediate Danger') : (t('emergency_title') || 'Urgent Medical Attention Recommended')}
        </h1>

        <p className="text-base md:text-lg text-white/90">
          {isCrisis
            ? (t('crisis_desc') || 'Your responses indicate an immediate safety or medical risk.')
            : (t('emergency_desc') || 'Your symptoms require prompt evaluation at an emergency facility.')}
        </p>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2">
          <a
            href="tel:112"
            className="flex items-center justify-center gap-2 py-4 px-5 bg-white text-red-700 font-bold rounded-xl hover:bg-red-50 transition-colors"
          >
            <PhoneCall className="w-5 h-5" />
            <span>Call 112 (Emergency)</span>
          </a>
          <a
            href="tel:108"
            className="flex items-center justify-center gap-2 py-4 px-5 bg-white text-slate-900 font-bold rounded-xl hover:bg-slate-100 transition-colors"
          >
            <PhoneCall className="w-5 h-5 text-red-600" />
            <span>Call 108 (Ambulance)</span>
          </a>
        </div>

        <div className="flex flex-col sm:flex-row gap-3 justify-center pt-2">
          <button
            type="button"
            onClick={() => router.push(`/${locale}/emergency`)}
            className="inline-flex items-center justify-center gap-2 px-6 py-3 bg-slate-900 text-white font-semibold rounded-xl hover:bg-slate-800 transition-colors"
          >
            <MapPin className="w-4 h-4" />
            <span>Find Nearest Emergency Care</span>
          </button>

          <button
            type="button"
            onClick={() => router.push(`/${locale}`)}
            className="px-6 py-3 bg-transparent border border-white/40 font-semibold rounded-xl hover:bg-white/10 transition-colors"
          >
            {t('return_home') || 'Return Home'}
          </button>
        </div>
      </div>
    </div>
  );
}
