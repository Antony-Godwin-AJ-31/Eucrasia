"use client";

import React, { useEffect } from 'react';
import { useTranslations } from 'next-intl';
import { motion } from 'framer-motion';
import { AlertCircle, Clock, CheckCircle, Info, ShieldAlert, Activity } from 'lucide-react';
import { useRHMStore } from '@/stores/rhmStore';
import { RHMEvent } from '@/types/rhm';

const getSeverityColor = (severity: string) => {
  switch (severity) {
    case 'CRITICAL': return 'text-red-600 bg-red-50 border-red-200';
    case 'HIGH': return 'text-orange-600 bg-orange-50 border-orange-200';
    case 'WARNING': return 'text-yellow-600 bg-yellow-50 border-yellow-200';
    case 'INFO':
    default:
      return 'text-blue-600 bg-blue-50 border-blue-200';
  }
};

const getSeverityIcon = (severity: string) => {
  switch (severity) {
    case 'CRITICAL': return <ShieldAlert className="w-5 h-5 text-red-600" />;
    case 'HIGH': return <AlertCircle className="w-5 h-5 text-orange-600" />;
    case 'WARNING': return <Activity className="w-5 h-5 text-yellow-600" />;
    case 'INFO':
    default:
      return <Info className="w-5 h-5 text-blue-600" />;
  }
};

export default function EventsPage() {
  const t = useTranslations('rhm');
  const { events, fetchEvents, isEventsLoading } = useRHMStore((state) => ({
    events: state.events,
    fetchEvents: state.fetchEvents,
    isEventsLoading: state.isEventsLoading,
  }));

  useEffect(() => {
    fetchEvents();
  }, [fetchEvents]);

  return (
    <div className="max-w-4xl mx-auto p-6 space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-pb-900 flex items-center gap-2">
          <Clock className="w-8 h-8 text-pb-500" />
          Event Timeline
        </h1>
        <p className="text-gray-600 mt-2">
          Monitor all remote health events, alerts, and system notifications.
        </p>
      </div>

      {isEventsLoading ? (
        <div className="flex justify-center p-8">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-pb-500"></div>
        </div>
      ) : (
        <div className="space-y-4">
          {events.length === 0 ? (
            <div className="text-center p-8 text-gray-500 bg-white rounded-xl border border-gray-200">
              No events found.
            </div>
          ) : (
            events.map((event: RHMEvent) => (
              <motion.div
                key={event.id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                className={`p-6 rounded-xl border bg-white shadow-sm flex flex-col md:flex-row gap-4 justify-between items-start`}
              >
                <div className="flex gap-4 items-start">
                  <div className={`p-2 rounded-full mt-1 ${getSeverityColor(event.severity)} border`}>
                    {getSeverityIcon(event.severity)}
                  </div>
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <h3 className="font-semibold text-gray-900 capitalize">
                        {event.event_type.replace(/_/g, ' ')}
                      </h3>
                      <span className={`px-2 py-0.5 rounded-full text-xs font-medium border ${getSeverityColor(event.severity)}`}>
                        {event.severity}
                      </span>
                      {event.status === 'RESOLVED' && (
                        <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-700 border border-green-200 flex items-center gap-1">
                          <CheckCircle className="w-3 h-3" /> Resolved
                        </span>
                      )}
                    </div>
                    <p className="text-gray-600 text-sm">{event.description}</p>
                    <div className="text-xs text-gray-400 mt-2 space-y-1">
                      <div>Created: {new Date(event.created_at).toLocaleString()}</div>
                      {event.status === 'RESOLVED' && event.resolved_at && (
                        <div>Resolved: {new Date(event.resolved_at).toLocaleString()}</div>
                      )}
                    </div>
                  </div>
                </div>
              </motion.div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
