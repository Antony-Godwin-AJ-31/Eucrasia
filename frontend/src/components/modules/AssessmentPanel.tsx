"use client";
import React from 'react';
import { useTranslations } from 'next-intl';
import Link from 'next/link';
import { Badge } from '../ui/Badge';

export const AssessmentPanel = () => {
  const t = useTranslations('assessment');

  return (
    <section className="py-24 bg-pb-900 w-full">
      <div className="max-w-5xl mx-auto px-6 md:px-12">
        <div className="bg-pb-800 border border-border-subtle rounded-3xl p-8 md:p-12 flex flex-col md:flex-row items-center gap-10">
          
          <div className="flex-1">
            <h2 className="text-3xl font-bold text-white mb-4">{t('title')}</h2>
            <p className="text-text-secondary mb-6 text-lg">{t('description')}</p>
            <div className="flex flex-wrap gap-3">
              <Badge variant="success">{t('features_list_1')}</Badge>
              <Badge variant="default">{t('features_list_2')}</Badge>
              <Badge variant="default">{t('features_list_3')}</Badge>
            </div>
          </div>
          
          <div className="flex-none flex flex-col items-center md:items-end w-full md:w-auto">
            <Link 
              href="/assessment"
              className="w-full md:w-auto inline-flex justify-center items-center h-14 px-10 text-lg font-bold rounded-xl bg-pb-500 hover:bg-pb-400 text-white transition-colors focus:ring-2 focus:ring-pb-400 focus:outline-none shadow-lg shadow-pb-500/20"
            >
              {t('start_cta')}
            </Link>
            <p className="text-text-muted text-sm mt-4 text-center md:text-right">
              {t('no_account_needed')}
            </p>
          </div>

        </div>
      </div>
    </section>
  );
};
