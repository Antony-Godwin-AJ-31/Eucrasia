"use client";
import React from 'react';
import { useTranslations } from 'next-intl';
import Link from 'next/link';
import { motion, useReducedMotion } from 'framer-motion';

export const HeroModule = () => {
  const t = useTranslations('hero');
  const shouldReduceMotion = useReducedMotion();
  const { usePathname } = require('next/navigation');
  const pathname = usePathname();
  const currentLocale = (pathname || '').split('/')[1] || 'en';

  return (
    <section className="w-full bg-pb-900 overflow-hidden border-b border-border-subtle relative min-h-[70vh] flex items-center">
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,_var(--tw-gradient-stops))] from-pb-800/50 via-pb-900 to-pb-900 pointer-events-none"></div>
      
      <div className="max-w-7xl mx-auto w-full px-6 md:px-12 py-16 flex flex-col lg:flex-row items-center relative z-10">
        
        <motion.div 
          className="flex-1 w-full lg:pr-12 mb-12 lg:mb-0"
          initial={false}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.6, ease: 'easeOut' }}
          suppressHydrationWarning
        >
          <h1 className="text-5xl md:text-6xl lg:text-7xl font-bold text-white leading-tight tracking-tight mb-6">
            {t('headline')}
          </h1>
          <p className="text-xl md:text-2xl text-text-secondary mb-10 max-w-2xl">
            {t('subheadline')}
          </p>
          <div className="flex flex-col sm:flex-row gap-4">
            <Link href={`/${currentLocale}/assessment`} className="inline-flex justify-center items-center h-14 px-8 text-lg font-medium rounded-lg bg-pb-500 hover:bg-pb-400 text-white transition-colors focus:ring-2 focus:ring-pb-400 focus:outline-none">
              {t('cta_primary')}
            </Link>
            <Link href={`/${currentLocale}/practitioner/login`} className="inline-flex justify-center items-center h-14 px-8 text-lg font-medium rounded-lg border border-border-subtle bg-surface-1 hover:bg-surface-2 text-text-primary transition-colors focus:ring-2 focus:ring-pb-400 focus:outline-none">
              {t('cta_secondary')}
            </Link>
          </div>
          
          {/* Quick-Access Module Links */}
          <div className="flex flex-wrap gap-3 mt-6">
            <Link href={`/${currentLocale}/emergency`} className="inline-flex items-center gap-2 px-4 py-2.5 text-sm font-semibold rounded-xl border border-red-200 bg-red-50 text-red-700 hover:bg-red-100 transition-colors">
              Emergency & Hospital Radar
            </Link>
            <Link href={`/${currentLocale}/pharmacy`} className="inline-flex items-center gap-2 px-4 py-2.5 text-sm font-semibold rounded-xl border border-slate-300 bg-white text-slate-900 hover:bg-slate-50 transition-colors">
              Medicine Delivery
            </Link>
            <Link href={`/${currentLocale}/delivery-partner`} className="inline-flex items-center gap-2 px-4 py-2.5 text-sm font-semibold rounded-xl border border-teal-200 bg-teal-50 text-teal-800 hover:bg-teal-100 transition-colors">
              Partner Login
            </Link>
          </div>
        </motion.div>

        <motion.div 
          className="flex-1 w-full flex justify-center lg:justify-end"
          initial={false}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.6, ease: 'easeOut', delay: 0.2 }}
          suppressHydrationWarning
        >
          <svg className="w-full max-w-lg aspect-square" viewBox="0 0 400 400" fill="none" xmlns="http://www.w3.org/2000/svg">
            <defs>
              <pattern id="hex-pattern" x="0" y="0" width="40" height="40" patternUnits="userSpaceOnUse">
                <path d="M20 0 L40 10 L40 30 L20 40 L0 30 L0 10 Z" stroke="rgba(255,255,255,0.05)" strokeWidth="1" fill="none" />
              </pattern>
            </defs>
            <rect width="400" height="400" fill="url(#hex-pattern)" />
            <circle cx="200" cy="200" r="100" fill="rgba(28, 63, 170, 0.2)" stroke="#1C3FAA" strokeWidth="2" />
            <circle cx="200" cy="200" r="150" stroke="rgba(255,255,255,0.1)" strokeWidth="1" strokeDasharray="5 5" />
            
            <circle cx="150" cy="150" r="8" fill="#16A97C" />
            <circle cx="250" cy="120" r="6" fill="#16A97C" opacity="0.6" />
            <circle cx="270" cy="230" r="10" fill="#16A97C" />
            <circle cx="130" cy="250" r="5" fill="#16A97C" opacity="0.8" />
            
            <path d="M150 150 L250 120 L270 230 L130 250 Z" stroke="#16A97C" strokeWidth="1" opacity="0.3" fill="none" />
          </svg>
        </motion.div>

      </div>
    </section>
  );
};
