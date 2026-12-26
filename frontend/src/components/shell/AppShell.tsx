'use client';

import React, { useEffect } from 'react';
import { TopBar } from './TopBar';
import { NavRail } from './NavRail';
import { MobileNav } from './MobileNav';
import { Footer } from './Footer';
import { SOSButton } from './SOSButton';
import { useLocale } from 'next-intl';
import { useSessionStore } from '@/stores/sessionStore';

export const AppShell = ({ children }: { children: React.ReactNode }) => {
  const locale = useLocale();
  const setLocale = useSessionStore((state) => state.setLocale);

  useEffect(() => {
    setLocale(locale);
  }, [locale, setLocale]);

  return (
    <div className="min-h-screen flex bg-[#FAF8F5] text-slate-900">
      <NavRail />

      <div className="flex-1 flex flex-col min-w-0">
        <TopBar />

        <main className="flex-1 flex flex-col pb-20 md:pb-0">
          {children}
        </main>

        <Footer />
      </div>

      <MobileNav />
      <SOSButton />
    </div>
  );
};
