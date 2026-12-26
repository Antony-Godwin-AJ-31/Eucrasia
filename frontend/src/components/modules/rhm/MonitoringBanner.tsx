'use client';

import React from 'react';
import { useTranslations } from 'next-intl';
import { AlertTriangle, Info } from 'lucide-react';
import { Button } from '@/components/ui';

export interface MonitoringBannerProps {
  status: 'ACTIVE' | 'PAUSED' | 'UNAVAILABLE' | 'DISABLED';
  pauseReason: string | null;
  onResume?: () => void;
}

export const MonitoringBanner: React.FC<MonitoringBannerProps> = ({ status, pauseReason, onResume }) => {
  const t = useTranslations('rhm');

  if (status === 'ACTIVE') {
    return null; // Or return a small green badge if preferred
  }

  const isUnavailable = status === 'UNAVAILABLE' || status === 'DISABLED';
  const bgColor = isUnavailable ? 'bg-red-500/10' : 'bg-amber-500/10';
  const borderColor = isUnavailable ? 'border-red-500/30' : 'border-amber-500/30';
  const iconColor = isUnavailable ? 'text-red-500' : 'text-amber-500';
  const Icon = isUnavailable ? AlertTriangle : Info;
  
  return (
    <div className={`w-full rounded-lg border ${borderColor} ${bgColor} p-4 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4`}>
      <div className="flex items-start space-x-3">
        <Icon className={`w-6 h-6 mt-0.5 flex-shrink-0 ${iconColor}`} />
        <div>
          <h3 className={`font-semibold ${iconColor}`}>
            {status === 'PAUSED' ? t('monitoring_paused') : t('monitoring_unavailable')}
          </h3>
          {pauseReason && (
            <p className="text-sm text-pb-100/80 mt-1">
              {pauseReason}
            </p>
          )}
        </div>
      </div>
      
      {status === 'PAUSED' && onResume && (
        <Button 
          onClick={onResume}
          className="whitespace-nowrap bg-ga-400 hover:bg-ga-400/90 text-pb-900 font-medium"
        >
          {t('resume_monitoring')}
        </Button>
      )}
    </div>
  );
};
