"use client";
import React from 'react';
import { useTranslations } from 'next-intl';

export const SplitInfoModule = ({ reversed = false }: { reversed?: boolean }) => {
  const t = useTranslations('hero');
  
  return (
    <section className="py-24 bg-pb-900 w-full">
      <div className={`max-w-7xl mx-auto px-6 md:px-12 flex flex-col gap-12 lg:items-center ${reversed ? 'lg:flex-row-reverse' : 'lg:flex-row'}`}>
        
        <div className="flex-1 w-full">
          <h2 className="text-3xl md:text-4xl font-bold text-white mb-6">
            Comprehensive Analysis
          </h2>
          <p className="text-lg text-text-secondary mb-8">
            Our platform evaluates physical, psychological, and physiological markers to build a complete picture of your health.
          </p>
          <ul className="space-y-4">
            {['End-to-end encryption for all health data', 'Immediate AI-driven preliminary insights', 'Seamless sharing with authorized practitioners'].map((item, i) => (
              <li key={i} className="flex items-start">
                <svg className="w-6 h-6 text-ga-500 shrink-0 mr-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                </svg>
                <span className="text-text-primary">{item}</span>
              </li>
            ))}
          </ul>
        </div>
        
        <div className="flex-1 w-full h-[400px] bg-pb-800 border border-border-subtle rounded-2xl relative overflow-hidden flex items-center justify-center">
          <svg width="100%" height="100%" viewBox="0 0 400 400" xmlns="http://www.w3.org/2000/svg">
            <defs>
              <pattern id="smallGrid" width="20" height="20" patternUnits="userSpaceOnUse">
                <path d="M 20 0 L 0 0 0 20" fill="none" stroke="rgba(255,255,255,0.05)" strokeWidth="1"/>
              </pattern>
            </defs>
            <rect width="100%" height="100%" fill="url(#smallGrid)" />
            <rect x="100" y="100" width="200" height="200" rx="20" fill="rgba(28, 63, 170, 0.1)" stroke="#1C3FAA" strokeWidth="2" />
            <path d="M150 200 L180 230 L250 150" stroke="#16A97C" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" fill="none" />
          </svg>
        </div>

      </div>
    </section>
  );
};
