'use client';

import React from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useLocale, useTranslations } from 'next-intl';
import { Home, ClipboardCheck, Activity, Ambulance, Pill } from 'lucide-react';

export const MobileNav = () => {
  const pathname = usePathname() || '/';
  const locale = useLocale();
  const t = useTranslations('nav');

  const navItems = [
    { href: `/${locale}`, label: t('home'), icon: Home, exact: true },
    { href: `/${locale}/assessment`, label: 'Assess', icon: ClipboardCheck },
    { href: `/${locale}/rhm`, label: 'Monitor', icon: Activity },
    { href: `/${locale}/pharmacy`, label: 'Meds', icon: Pill },
    { href: `/${locale}/emergency`, label: 'SOS', icon: Ambulance, danger: true },
  ];

  return (
    <nav className="md:hidden fixed bottom-0 left-0 right-0 bg-white/95 backdrop-blur border-t border-slate-200 px-2 py-2 flex justify-around items-center z-40">
      {navItems.map((item) => {
        const isActive = item.exact ? pathname === item.href : pathname.startsWith(item.href);
        const Icon = item.icon;
        return (
          <Link
            key={item.href}
            href={item.href}
            className={`flex flex-col items-center gap-0.5 px-3 py-1 rounded-xl text-[11px] font-semibold ${
              isActive
                ? item.danger
                  ? 'text-rose-700 bg-rose-50'
                  : 'text-teal-800 bg-teal-50'
                : 'text-slate-500 hover:text-slate-900'
            }`}
          >
            <Icon className="w-4 h-4" />
            <span>{item.label}</span>
          </Link>
        );
      })}
    </nav>
  );
};
