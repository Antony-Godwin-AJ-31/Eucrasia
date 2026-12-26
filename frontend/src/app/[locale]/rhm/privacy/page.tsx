"use client";

import React, { useEffect } from 'react';
import { useTranslations } from 'next-intl';
import { motion } from 'framer-motion';
import { Shield, Download, Trash2, Clock, Check, X } from 'lucide-react';
import { useRHMStore } from '@/stores/rhmStore';

export default function PrivacyPage() {
  const t = useTranslations('rhm');
  const { fetchPrivacyCenter, consents, grantConsent, revokeConsent, access_history } = useRHMStore((state: any) => ({
    fetchPrivacyCenter: state.fetchPrivacyCenter || (() => {}),
    consents: state.consents || [],
    grantConsent: state.grantConsent || (() => {}),
    revokeConsent: state.revokeConsent || (() => {}),
    access_history: state.access_history || []
  }));

  useEffect(() => {
    fetchPrivacyCenter();
  }, [fetchPrivacyCenter]);

  return (
    <div className="max-w-4xl mx-auto p-6 space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-pb-900 flex items-center gap-2">
          <Shield className="w-8 h-8 text-pb-500" />
          {t('privacy.title', { fallback: 'Privacy Center' })}
        </h1>
        <p className="text-gray-600 mt-2">
          {t('privacy.subtitle', { fallback: 'Manage your health data privacy and consents.' })}
        </p>
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
        <div className="p-6 border-b border-gray-200 bg-gray-50">
          <h2 className="text-xl font-semibold text-gray-900">{t('privacy.consentsTitle', { fallback: 'Data Consents' })}</h2>
        </div>
        <div className="p-6 space-y-6">
          {consents.length > 0 ? consents.map((consent: any) => (
            <div key={consent.id} className="flex items-center justify-between border-b border-gray-100 pb-4 last:border-0 last:pb-0">
              <div>
                <h3 className="font-medium text-gray-900">{consent.name}</h3>
                <p className="text-sm text-gray-500">{consent.description}</p>
              </div>
              <label className="relative inline-flex items-center cursor-pointer">
                <input 
                  type="checkbox" 
                  className="sr-only peer" 
                  checked={consent.granted}
                  onChange={(e) => e.target.checked ? grantConsent(consent.id) : revokeConsent(consent.id)}
                />
                <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-pb-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-pb-500"></div>
              </label>
            </div>
          )) : (
            <p className="text-gray-500">{t('privacy.noConsents', { fallback: 'No consents available.' })}</p>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
          <div className="flex items-center gap-3 mb-4">
            <div className="bg-blue-50 p-3 rounded-lg"><Download className="w-6 h-6 text-blue-600" /></div>
            <h2 className="text-xl font-semibold text-gray-900">{t('privacy.exportData', { fallback: 'Export Data' })}</h2>
          </div>
          <p className="text-sm text-gray-600 mb-6">Download a copy of all your health data securely.</p>
          <button className="w-full py-2.5 bg-white border border-blue-600 text-blue-600 rounded-lg hover:bg-blue-50 font-medium transition-colors">
            {t('privacy.requestExport', { fallback: 'Request Export' })}
          </button>
        </div>

        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
          <div className="flex items-center gap-3 mb-4">
            <div className="bg-red-50 p-3 rounded-lg"><Trash2 className="w-6 h-6 text-red-600" /></div>
            <h2 className="text-xl font-semibold text-gray-900">{t('privacy.deleteData', { fallback: 'Delete Data' })}</h2>
          </div>
          <p className="text-sm text-gray-600 mb-6">Permanently remove your data from our servers.</p>
          <button className="w-full py-2.5 bg-white border border-red-600 text-red-600 rounded-lg hover:bg-red-50 font-medium transition-colors">
            {t('privacy.requestDeletion', { fallback: 'Request Deletion' })}
          </button>
        </div>
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
        <div className="p-6 border-b border-gray-200 bg-gray-50 flex items-center gap-2">
          <Clock className="w-5 h-5 text-gray-500" />
          <h2 className="text-xl font-semibold text-gray-900">{t('privacy.accessHistory', { fallback: 'Access History' })}</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-gray-50/50 text-gray-500 text-sm border-b border-gray-100">
                <th className="p-4 font-medium">Date</th>
                <th className="p-4 font-medium">Accessor</th>
                <th className="p-4 font-medium">Action</th>
                <th className="p-4 font-medium">Status</th>
              </tr>
            </thead>
            <tbody>
              {access_history.length > 0 ? access_history.map((log: any, idx: number) => (
                <tr key={idx} className="border-b border-gray-50 last:border-0 hover:bg-gray-50/50">
                  <td className="p-4 text-sm text-gray-600">{new Date(log.timestamp).toLocaleString()}</td>
                  <td className="p-4 text-sm font-medium text-gray-900">{log.accessor}</td>
                  <td className="p-4 text-sm text-gray-600">{log.action}</td>
                  <td className="p-4 text-sm">
                    {log.status === 'success' ? (
                      <span className="inline-flex items-center gap-1 text-green-600 bg-green-50 px-2 py-1 rounded-md text-xs font-medium">
                        <Check className="w-3 h-3" /> Success
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-red-600 bg-red-50 px-2 py-1 rounded-md text-xs font-medium">
                        <X className="w-3 h-3" /> Failed
                      </span>
                    )}
                  </td>
                </tr>
              )) : (
                <tr>
                  <td colSpan={4} className="p-8 text-center text-gray-500">
                    {t('privacy.noHistory', { fallback: 'No access history recorded.' })}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
