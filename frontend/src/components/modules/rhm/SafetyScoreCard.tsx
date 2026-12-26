'use client';

import React from 'react';
import { motion } from 'framer-motion';
import { useTranslations } from 'next-intl';
import { ShieldCheck, AlertCircle, ShieldAlert, ShieldQuestion } from 'lucide-react';

export interface SafetyScoreCardProps {
  status: 'NORMAL' | 'ATTENTION' | 'CRITICAL' | 'MONITORING_UNAVAILABLE';
  reasons?: string[];
}

export const SafetyScoreCard: React.FC<SafetyScoreCardProps> = ({ status, reasons }) => {
  const t = useTranslations('rhm');

  const config = {
    NORMAL: {
      color: 'text-green-500',
      bg: 'bg-green-500/10',
      border: 'border-green-500/20',
      gradient: 'from-green-500/20 to-transparent',
      icon: <ShieldCheck className="w-12 h-12 text-green-500" />,
      label: t('status_normal'),
      pulse: false,
    },
    ATTENTION: {
      color: 'text-amber-500',
      bg: 'bg-amber-500/10',
      border: 'border-amber-500/20',
      gradient: 'from-amber-500/20 to-transparent',
      icon: <AlertCircle className="w-12 h-12 text-amber-500" />,
      label: t('status_attention'),
      pulse: false,
    },
    CRITICAL: {
      color: 'text-red-500',
      bg: 'bg-red-500/10',
      border: 'border-red-500/20',
      gradient: 'from-red-500/20 to-transparent',
      icon: <ShieldAlert className="w-12 h-12 text-red-500" />,
      label: t('status_critical'),
      pulse: true,
    },
    MONITORING_UNAVAILABLE: {
      color: 'text-gray-400',
      bg: 'bg-gray-500/10',
      border: 'border-gray-500/20',
      gradient: 'from-gray-500/20 to-transparent',
      icon: <ShieldQuestion className="w-12 h-12 text-gray-400" />,
      label: t('status_unavailable'),
      pulse: false,
    },
  };

  const current = config[status];

  return (
    <div className={`relative overflow-hidden rounded-2xl bg-pb-800 border ${current.border} p-6 shadow-lg`}>
      <div className={`absolute top-0 left-0 w-full h-full bg-gradient-to-b ${current.gradient} opacity-50`} />
      
      <div className="relative z-10 flex flex-col items-center justify-center text-center space-y-4">
        <motion.div
          animate={current.pulse ? { scale: [1, 1.1, 1], opacity: [1, 0.8, 1] } : {}}
          transition={current.pulse ? { repeat: Infinity, duration: 1.5 } : {}}
          className={`p-4 rounded-full ${current.bg}`}
        >
          {current.icon}
        </motion.div>
        
        <div>
          <h3 className="text-sm font-medium text-pb-100/70 uppercase tracking-wider mb-1">
            {t('overall_status')}
          </h3>
          <p className={`text-2xl font-bold ${current.color}`}>
            {current.label}
          </p>
        </div>

        {reasons && reasons.length > 0 && (
          <div className="mt-4 w-full text-left bg-pb-900/50 rounded-lg p-4">
            <ul className="list-disc list-inside space-y-1 text-sm text-pb-100/80">
              {reasons.map((reason, idx) => (
                <li key={idx}>{reason}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
};
