'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useLocale, useTranslations } from 'next-intl';
import {
  Menu,
  X,
  Home,
  ClipboardCheck,
  Activity,
  Users,
  Stethoscope,
  Ambulance,
  Pill,
  FileText,
  Truck,
  Languages,
} from 'lucide-react';

export const TopBar = () => {
  const locale = useLocale();
  const pathname = usePathname() || '/';
  const router = useRouter();
  const t = useTranslations('nav');
  const [drawerOpen, setDrawerOpen] = useState(false);

  const switchLocale = () => {
    const newLocale = locale === 'en' ? 'ta' : 'en';
    const pathWithoutLocale = pathname.replace(`/${locale}`, '') || '/';
    setDrawerOpen(false);
    router.push(`/${newLocale}${pathWithoutLocale}`);
  };

  const patientGroup = [
    { href: `/${locale}`, label: t('home'), icon: Home },
    { href: `/${locale}/assessment`, label: t('assessment'), icon: ClipboardCheck },
    { href: `/${locale}/rhm`, label: t('health_monitor'), icon: Activity },
    { href: `/${locale}/rhm/caregiver`, label: t('caregiver_portal'), icon: Users },
    { href: `/${locale}/pharmacy`, label: t('medicine_delivery'), icon: Pill },
    { href: `/${locale}/prescriptions`, label: t('prescriptions'), icon: FileText },
    { href: `/${locale}/emergency`, label: t('emergency'), icon: Ambulance },
  ];

  const professionalGroup = [
    { href: `/${locale}/practitioner/login`, label: t('practitioners'), icon: Stethoscope },
    { href: `/${locale}/delivery-partner`, label: t('delivery_partner'), icon: Truck },
  ];

  return (
    <>
      <header className="md:hidden h-14 px-4 bg-[#FDFCF9] border-b border-[#E5E0D5] flex items-center justify-between sticky top-0 z-30">
        <Link href={`/${locale}`} className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-[#0F4C3A] text-white flex items-center justify-center font-bold text-xs">
            E
          </div>
          <span className="font-bold text-slate-900 tracking-wide text-base">EUCRASIA</span>
        </Link>

        <div className="flex items-center gap-2">
          <button
            onClick={switchLocale}
            className="px-2.5 py-1.5 rounded-lg bg-[#F2EFE9] border border-[#E5E0D5] text-xs font-semibold text-slate-800"
          >
            {locale === 'en' ? 'தமிழ்' : 'EN'}
          </button>
          <button
            onClick={() => setDrawerOpen(true)}
            className="p-2 rounded-lg text-slate-700 hover:bg-[#F2EFE9]"
            aria-label={t('open_menu')}
          >
            <Menu className="w-5 h-5" />
          </button>
        </div>
      </header>

      {drawerOpen && (
        <div className="fixed inset-0 z-50 md:hidden bg-slate-900/40 backdrop-blur-xs flex justify-end">
          <div className="w-72 bg-[#FDFCF9] h-full border-l border-[#E5E0D5] p-5 flex flex-col justify-between shadow-xl overflow-y-auto">
            <div className="space-y-5">
              <div className="flex items-center justify-between pb-3 border-b border-[#E5E0D5]">
                <span className="font-bold text-slate-900 text-lg">Eucrasia Portals</span>
                <button
                  onClick={() => setDrawerOpen(false)}
                  className="p-1.5 rounded-lg text-slate-500 hover:bg-[#F2EFE9]"
                  aria-label={t('close_menu')}
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              <div className="space-y-1">
                <p className="px-3 text-[10px] font-bold uppercase tracking-[0.14em] text-slate-500">
                  {t('group_patient_care')}
                </p>
                {patientGroup.map((item) => {
                  const Icon = item.icon;
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={() => setDrawerOpen(false)}
                      className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium text-slate-800 hover:bg-[#F2EFE9]"
                    >
                      <Icon className="w-4 h-4 text-[#0F4C3A]" />
                      <span>{item.label}</span>
                    </Link>
                  );
                })}
              </div>

              <div className="space-y-1 pt-3 border-t border-[#E5E0D5]">
                <p className="px-3 text-[10px] font-bold uppercase tracking-[0.14em] text-slate-500">
                  {t('group_clinician')} / {t('workspace_partner')}
                </p>
                {professionalGroup.map((item) => {
                  const Icon = item.icon;
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={() => setDrawerOpen(false)}
                      className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium text-slate-800 hover:bg-[#F2EFE9]"
                    >
                      <Icon className="w-4 h-4 text-[#0F4C3A]" />
                      <span>{item.label}</span>
                    </Link>
                  );
                })}
              </div>
            </div>

            <button
              onClick={switchLocale}
              className="mt-6 flex items-center justify-center gap-2 px-3 py-2.5 rounded-lg text-xs font-semibold bg-white border border-[#E5E0D5] text-slate-800"
            >
              <Languages className="w-4 h-4 text-[#0F4C3A]" />
              {locale === 'en' ? 'Switch to Tamil' : 'Switch to English'}
            </button>
          </div>
        </div>
      )}
    </>
  );
};
