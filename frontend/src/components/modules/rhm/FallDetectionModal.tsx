'use client';

import React, { useState, useEffect } from 'react';
import { AlertTriangle, PhoneCall, CheckCircle } from 'lucide-react';
import { useRHMStore } from '@/stores/rhmStore';

export const FallDetectionModal: React.FC = () => {
  const confirmFall = useRHMStore((state) => state.confirmFall);
  const [isVisible, setIsVisible] = useState(true);
  const [countdown, setCountdown] = useState(60);

  useEffect(() => {
    if (!isVisible) return;
    if (countdown <= 0) {
      void handleHelp();
      return;
    }
    const timer = setInterval(() => setCountdown((prev) => prev - 1), 1000);
    return () => clearInterval(timer);
  }, [countdown, isVisible]);

  const handleOk = async () => {
    await confirmFall('OK');
    setIsVisible(false);
  };

  const handleHelp = async () => {
    await confirmFall('HELP');
    setIsVisible(false);
  };

  if (!isVisible) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm">
      <div className="bg-white border-2 border-rose-500 rounded-2xl p-8 max-w-md w-full shadow-2xl text-center flex flex-col items-center">
        <div className="bg-rose-100 text-rose-700 rounded-full p-4 mb-4">
          <AlertTriangle className="w-12 h-12" />
        </div>
        <h2 className="text-2xl font-bold text-slate-900 mb-1">Fall Detected</h2>
        <p className="text-sm text-slate-600 mb-6">
          Sudden impact was detected by your sensor. Confirm whether you are okay.
        </p>
        <div className="text-5xl font-bold text-rose-700 mb-8 font-mono tabular-nums">
          {countdown}s
        </div>
        <div className="flex flex-col gap-3 w-full">
          <button
            onClick={handleHelp}
            className="w-full bg-rose-700 hover:bg-rose-800 text-white text-base font-bold py-3.5 rounded-xl flex items-center justify-center gap-2"
          >
            <PhoneCall className="w-5 h-5" /> I Need Help (Alert Caregiver)
          </button>
          <button
            onClick={handleOk}
            className="w-full bg-slate-100 hover:bg-slate-200 border border-slate-300 text-slate-900 text-base font-semibold py-3.5 rounded-xl flex items-center justify-center gap-2"
          >
            <CheckCircle className="w-5 h-5 text-emerald-600" /> I am OK
          </button>
        </div>
      </div>
    </div>
  );
};
