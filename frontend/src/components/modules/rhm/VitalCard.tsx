'use client';

import React from 'react';
import { TrendingUp, TrendingDown, Minus, Activity, HelpCircle } from 'lucide-react';
import { Badge } from '@/components/ui';

export interface VitalCardProps {
  type: string;
  label: string;
  value: number | null;
  unit: string;
  measuredAt: string | null;
  source: string | null;
  quality: string;
  trend: 'rising' | 'falling' | 'stable' | 'unknown' | null;
  hasData: boolean;
}

export const VitalCard: React.FC<VitalCardProps> = ({
  label,
  value,
  unit,
  measuredAt,
  source,
  quality,
  trend,
  hasData,
}) => {
  const getTrendIcon = () => {
    switch (trend) {
      case 'rising': return <TrendingUp className="w-4 h-4 text-pb-100/70" />;
      case 'falling': return <TrendingDown className="w-4 h-4 text-pb-100/70" />;
      case 'stable': return <Minus className="w-4 h-4 text-pb-100/70" />;
      case 'unknown':
      default: return <HelpCircle className="w-4 h-4 text-pb-100/70" />;
    }
  };

  return (
    <div className="bg-pb-800 rounded-xl p-5 border border-pb-700 shadow-sm flex flex-col justify-between h-full">
      <div className="flex justify-between items-start mb-4">
        <div className="flex items-center space-x-2">
          <div className="p-2 bg-pb-700 rounded-lg">
            <Activity className="w-5 h-5 text-ga-400" />
          </div>
          <h4 className="font-semibold text-pb-100">{label}</h4>
        </div>
        {hasData && trend && (
          <div className="flex items-center space-x-1" title={`Trend: ${trend}`}>
            {getTrendIcon()}
          </div>
        )}
      </div>

      <div className="flex-grow flex flex-col justify-center my-2">
        {!hasData ? (
          <p className="text-pb-100/50 italic text-sm">No recent readings</p>
        ) : (
          <div className="flex items-baseline space-x-1">
            <span className="text-4xl font-bold text-pb-100">
              {value !== null ? value : '--'}
            </span>
            <span className="text-sm text-pb-100/60">{unit}</span>
          </div>
        )}
      </div>

      {(source || quality) && (
        <div className="mt-4 pt-3 border-t border-pb-700/50 flex justify-between items-center text-xs text-pb-100/50">
          <span className="truncate pr-2">{source || 'Health wearable'}</span>
          {quality && (
            <Badge variant="secondary" className="text-[10px] py-0 border-pb-600">
              {quality === 'VALID' ? 'Good signal' : 'Check signal'}
            </Badge>
          )}
        </div>
      )}
    </div>
  );
};
