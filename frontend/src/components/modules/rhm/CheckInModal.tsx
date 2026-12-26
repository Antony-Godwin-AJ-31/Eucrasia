'use client';

import React, { useState } from 'react';
import { HeartPulse, PhoneCall, CheckCircle } from 'lucide-react';
import { useRHMStore } from '@/stores/rhmStore';

export const CheckInModal: React.FC = () => {
  const confirmCheckIn = useRHMStore((state) => state.confirmCheckIn);
  const [isVisible, setIsVisible] = useState(true);

  const handleOk = async () => {
    await confirmCheckIn('OK');
    setIsVisible(false);
  };

  const handleHelp = async () => {
    await confirmCheckIn('HELP');
    setIsVisible(false);
  };

  if (!isVisible) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm">
      <div className="bg-white border-2 border-teal-600 rounded-2xl p-8 max-w-md w-full shadow-2xl text-center flex flex-col items-center">
        <div className="bg-teal-50 text-teal-700 rounded-full p-4 mb-4">
          <HeartPulse className="w-12 h-12" />
        </div>
        <h2 className="text-2xl font-bold text-slate-900 mb-1">Scheduled Check-In</h2>
        <p className="text-sm text-slate-600 mb-8">
          Please confirm you are doing well, or request caregiver assistance.
        </p>
        <div className="flex flex-col gap-3 w-full">
          <button
            onClick={handleOk}
            className="w-full bg-teal-700 hover:bg-teal-800 text-white text-base font-bold py-3.5 rounded-xl flex items-center justify-center gap-2"
          >
            <CheckCircle className="w-5 h-5" /> I am OK
          </button>
          <button
            onClick={handleHelp}
            className="w-full bg-rose-50 hover:bg-rose-100 border border-rose-200 text-rose-800 text-base font-semibold py-3.5 rounded-xl flex items-center justify-center gap-2"
          >
            <PhoneCall className="w-5 h-5" /> I Need Help
          </button>
        </div>
      </div>
    </div>
  );
};
