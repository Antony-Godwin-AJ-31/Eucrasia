"use client";

import React from 'react';
import { useTranslations } from 'next-intl';
import { Trash2, User, Phone, Share2 } from 'lucide-react';
import { motion } from 'framer-motion';

// Using a partial interface since the actual one from types isn't provided directly in prompt
interface RHMSharing {
  id: string;
  recipient_name: string;
  recipient_contact: string;
  share_type: string;
  data_categories: string[];
}

interface SharingCardProps {
  sharing: RHMSharing;
  onRemove: (id: string) => void;
}

export const SharingCard: React.FC<SharingCardProps> = ({ sharing, onRemove }) => {
  const t = useTranslations('rhm');

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-white dark:bg-slate-800 rounded-xl p-5 border border-slate-100 dark:border-slate-700 shadow-sm flex flex-col space-y-4"
    >
      <div className="flex justify-between items-start">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 rounded-full bg-pb-100 dark:bg-pb-900/30 flex items-center justify-center text-pb-500">
            <User className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
              {sharing.recipient_name}
            </h3>
            <div className="flex items-center text-xs text-slate-500 mt-1">
              <Phone className="w-3 h-3 mr-1" />
              {sharing.recipient_contact}
            </div>
          </div>
        </div>
        
        <button
          onClick={() => onRemove(sharing.id)}
          className="p-2 text-slate-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-full transition-colors"
          aria-label={t('removeSharing')}
        >
          <Trash2 className="w-4 h-4" />
        </button>
      </div>

      <div className="pt-3 border-t border-slate-100 dark:border-slate-700">
        <div className="flex items-center text-xs font-medium text-slate-500 mb-2">
          <Share2 className="w-3 h-3 mr-1" />
          <span className="capitalize">{sharing.share_type}</span>
        </div>
        <div className="flex flex-wrap gap-2">
          {sharing.data_categories.map((category) => (
            <span
              key={category}
              className="inline-flex items-center px-2 py-1 rounded-md bg-slate-100 dark:bg-slate-700 text-[10px] font-medium text-slate-600 dark:text-slate-300 capitalize"
            >
              {category.replace(/_/g, ' ')}
            </span>
          ))}
        </div>
      </div>
    </motion.div>
  );
};
