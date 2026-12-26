"use client";

import React from 'react';
import { Clock, Smartphone, Activity } from 'lucide-react';
import { motion } from 'framer-motion';

interface LastSeenCardProps {
  timestamp: string | null;
  sourceDevice: string | null;
  eventType: string | null;
}

export const LastSeenCard: React.FC<LastSeenCardProps> = ({
  timestamp,
  sourceDevice,
  eventType,
}) => {
  if (!timestamp) {
    return null;
  }

  const date = new Date(timestamp);
  const formattedDate = new Intl.DateTimeFormat('en-US', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date);
  const displaySource = !sourceDevice || sourceDevice === 'unknown_device' ? 'Connected wearable' : sourceDevice;
  const displayEvent = eventType === 'VITAL_READING_INGESTED'
    ? 'Health reading received'
    : eventType?.replace(/_/g, ' ').toLowerCase().replace(/^./, letter => letter.toUpperCase());

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-white dark:bg-slate-800 rounded-xl p-4 shadow-sm border border-slate-100 dark:border-slate-700 flex flex-col space-y-3"
    >
      <div className="flex items-center text-slate-600 dark:text-slate-300">
        <Clock className="w-4 h-4 mr-2 text-pb-500" />
        <span className="text-sm font-medium">Last update: {formattedDate}</span>
      </div>
      
      {(sourceDevice || eventType) && (
        <div className="flex items-center space-x-4 text-xs text-slate-500 dark:text-slate-400">
          {sourceDevice && (
            <div className="flex items-center">
              <Smartphone className="w-3 h-3 mr-1" />
              <span>{displaySource}</span>
            </div>
          )}
          {eventType && (
            <div className="flex items-center">
              <Activity className="w-3 h-3 mr-1" />
              <span>{displayEvent}</span>
            </div>
          )}
        </div>
      )}
    </motion.div>
  );
};
