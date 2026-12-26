"use client";

import React from 'react';
import { useRouter } from 'next/navigation';
import AddDeviceWizard from '@/components/modules/rhm/AddDeviceWizard';
import { useLocale } from 'next-intl';
import { Watch, ArrowLeft } from 'lucide-react';

export default function AddDevicePage() {
  const router = useRouter();
  const locale = useLocale();

  const navigateBack = () => {
    router.push(`/${locale}/rhm`);
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 py-8 px-4 sm:px-6 lg:px-8">
      <div className="max-w-4xl mx-auto">
        <button
          type="button"
          onClick={navigateBack}
          className="inline-flex items-center gap-2 text-xs font-semibold text-slate-600 hover:text-slate-900 transition-colors mb-6 bg-white px-3.5 py-2 rounded-lg border border-slate-200"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>Back to Health Monitor</span>
        </button>

        <div className="mb-8 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-teal-50 border border-teal-200 text-teal-800 text-xs font-semibold mb-2">
              <Watch className="w-3.5 h-3.5" />
              <span>Device & Health App Connection</span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 tracking-tight">
              Connect Wearable or Phone Health App
            </h1>
            <p className="text-slate-600 text-sm mt-1 max-w-2xl">
              Pair any Bluetooth monitoring device, link Apple Health or Android Health Connect via bridge token, import health exports, or log home clinical readings.
            </p>
          </div>
        </div>

        <AddDeviceWizard onComplete={navigateBack} onCancel={navigateBack} />
      </div>
    </div>
  );
}
