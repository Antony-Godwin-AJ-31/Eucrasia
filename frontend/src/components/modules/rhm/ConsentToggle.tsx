"use client";

import React from 'react';
import { motion } from 'framer-motion';
import { useTranslations } from 'next-intl';

interface ConsentToggleProps {
  category: string;
  purpose: string;
  isGranted: boolean;
  onToggle: (granted: boolean) => void;
  isLoading?: boolean;
}

export const ConsentToggle: React.FC<ConsentToggleProps> = ({
  category,
  purpose,
  isGranted,
  onToggle,
  isLoading = false,
}) => {
  const t = useTranslations('rhm');

  return (
    <div className="flex items-center justify-between p-4 bg-white dark:bg-slate-800 rounded-xl border border-slate-100 dark:border-slate-700 shadow-sm">
      <div className="flex flex-col pr-4">
        <span className="text-sm font-semibold text-slate-900 dark:text-white capitalize">
          {category.replace(/_/g, ' ')}
        </span>
        <span className="text-xs text-slate-500 dark:text-slate-400 mt-1">
          {purpose}
        </span>
      </div>
      
      <button
        type="button"
        role="switch"
        aria-checked={isGranted}
        disabled={isLoading}
        onClick={() => onToggle(!isGranted)}
        className={`relative inline-flex h-6 w-11 flex-shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-none focus:ring-2 focus:ring-pb-500 focus:ring-offset-2 ${
          isGranted ? 'bg-pb-500' : 'bg-slate-200 dark:bg-slate-600'
        } ${isLoading ? 'opacity-50 cursor-not-allowed' : ''}`}
      >
        <span className="sr-only">{t('toggleConsent')}</span>
        <span
          className={`pointer-events-none inline-block h-5 w-5 transform rounded-full bg-white shadow ring-0 transition duration-200 ease-in-out ${
            isGranted ? 'translate-x-5' : 'translate-x-0'
          }`}
        />
      </button>
    </div>
  );
};
