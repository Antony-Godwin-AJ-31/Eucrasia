'use client';

import React from 'react';
import { useTranslations } from 'next-intl';
import { ShieldAlert, FileCheck2, KeyRound, UserCheck, PhoneCall } from 'lucide-react';

export const Footer = () => {
  const tCommon = useTranslations('common');
  const tFooter = useTranslations('footer');

  const safeguards = [
    { icon: FileCheck2, label: 'Schedule H / H1 / X Prescription Gating' },
    { icon: KeyRound, label: 'OTP-Verified Pharmacy & Courier Handover' },
    { icon: UserCheck, label: 'Patient-Controlled Data & Caregiver Sharing' },
    { icon: PhoneCall, label: 'India Emergency Helplines: 112 / 108 / 102' },
  ];

  return (
    <footer className="w-full py-7 px-6 border-t border-[#E5E0D5] bg-[#FDFCF9] mt-auto">
      <div className="max-w-7xl mx-auto space-y-5">
        <div className="rounded-xl bg-[#FAF8F5] border border-[#E5E0D5] p-4 flex items-start gap-3">
          <ShieldAlert className="w-4 h-4 text-amber-800 shrink-0 mt-0.5" />
          <p className="text-xs sm:text-[13px] text-slate-700 leading-relaxed">
            {tCommon('disclaimer')}
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
          {safeguards.map((item) => {
            const Icon = item.icon;
            return (
              <div
                key={item.label}
                className="flex items-center gap-2 px-3 py-2 rounded-lg bg-white border border-[#E5E0D5] text-xs font-medium text-slate-700"
              >
                <Icon className="w-3.5 h-3.5 text-[#0F4C3A] shrink-0" />
                <span>{item.label}</span>
              </div>
            );
          })}
        </div>

        <div className="flex flex-col sm:flex-row justify-between items-center gap-2 pt-2 border-t border-[#E5E0D5] text-xs text-slate-500">
          <p className="font-medium text-slate-600">{tFooter('tagline')}</p>
          <p>{tFooter('copyright')}</p>
        </div>
      </div>
    </footer>
  );
};
