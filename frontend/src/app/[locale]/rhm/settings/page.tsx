"use client";

import React, { useEffect, useState } from 'react';
import { useTranslations } from 'next-intl';
import { Settings, Activity, Clock, Timer, Navigation, HeartPulse, UserPlus, Trash2 } from 'lucide-react';
import { useRHMStore } from '@/stores/rhmStore';
import { GeolocationMode, RHMConfig } from '@/types/rhm';

export default function SettingsPage() {
  const t = useTranslations('rhm');
  const { 
    monitoringState, 
    enableMonitoring, 
    disableMonitoring,
    config,
    fetchConfig,
    updateConfig,
    contacts,
    fetchContacts,
    addContact,
    deleteContact
  } = useRHMStore((state) => ({
    monitoringState: state.monitoringState,
    enableMonitoring: state.enableMonitoring,
    disableMonitoring: state.disableMonitoring,
    config: state.config,
    fetchConfig: state.fetchConfig,
    updateConfig: state.updateConfig,
    contacts: state.contacts,
    fetchContacts: state.fetchContacts,
    addContact: state.addContact,
    deleteContact: state.deleteContact
  }));

  const monitoringEnabled = monitoringState?.monitoring_status === 'ACTIVE';

  const [newContact, setNewContact] = useState({ name: '', phone: '', email: '', relationship: '', priority: 1 });
  const [contactError, setContactError] = useState('');
  const [localConfig, setLocalConfig] = useState<RHMConfig | null>(null);

  useEffect(() => {
    fetchConfig();
    fetchContacts();
  }, [fetchConfig, fetchContacts]);

  useEffect(() => {
    if (config) {
      setLocalConfig(config);
    }
  }, [config]);

  const handleConfigUpdate = (key: keyof RHMConfig, value: any) => {
    if (!localConfig) return;
    const updated = { ...localConfig, [key]: value };
    setLocalConfig(updated);
    updateConfig({ [key]: value });
  };

  const handleAddContact = async (e: React.FormEvent) => {
    e.preventDefault();
    setContactError('');
    try {
      await addContact({ ...newContact, email: newContact.email || null, is_enabled: true });
      setNewContact({ name: '', phone: '', email: '', relationship: '', priority: 1 });
    } catch {
      setContactError('We couldn’t add this contact. Check the details and selected priority, then try again.');
    }
  };

  return (
    <div className="max-w-4xl mx-auto p-6 space-y-8 pb-20">
      <div>
        <h1 className="text-3xl font-bold text-pb-900 flex items-center gap-2">
          <Settings className="w-8 h-8 text-pb-500" />
          {t('settings.title', { fallback: 'RHM Settings' })}
        </h1>
        <p className="text-gray-600 mt-2">
          {t('settings.subtitle', { fallback: 'Configure your Remote Health Monitoring preferences.' })}
        </p>
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden p-6 space-y-6">
        <div className="flex items-center justify-between">
          <div className="flex items-start gap-4">
            <div className={`p-3 rounded-xl ${monitoringEnabled ? 'bg-pb-100' : 'bg-gray-100'}`}>
              <Activity className={`w-6 h-6 ${monitoringEnabled ? 'text-pb-600' : 'text-gray-500'}`} />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-gray-900">
                {t('settings.monitoringToggle', { fallback: 'Active Monitoring' })}
              </h2>
              <p className="text-sm text-gray-500 mt-1 max-w-md">
                {t('settings.monitoringDesc', { fallback: 'Allow background sync and continuous health monitoring from your connected devices.' })}
              </p>
            </div>
          </div>
          
          <label className="relative inline-flex items-center cursor-pointer">
            <input 
              type="checkbox" 
              className="sr-only peer" 
              checked={monitoringEnabled}
              onChange={(e) => e.target.checked ? enableMonitoring() : disableMonitoring()}
            />
            <div className="w-14 h-7 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-pb-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-6 after:w-6 after:transition-all peer-checked:bg-pb-500"></div>
          </label>
        </div>

        {/* Phase 2 Configuration Settings */}
        {localConfig && (
          <>
            <hr className="border-gray-100" />
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              
              {/* Patient age selects the age-specific target ranges. */}
              <div className="space-y-3">
                <div className="flex items-center gap-2 text-gray-900 font-medium">Patient age</div>
                <p className="text-sm text-gray-500">Used to select age-specific activity, sleep, stress and resting heart-rate targets.</p>
                <input
                  type="number"
                  min="18"
                  max="120"
                  className="w-full rounded-lg border-gray-300 border p-2.5 text-sm focus:ring-pb-500 focus:border-pb-500"
                  value={localConfig.patient_age ?? ''}
                  onChange={(e) => setLocalConfig({ ...localConfig, patient_age: e.target.value ? Number(e.target.value) : null })}
                  onBlur={(e) => e.target.value && handleConfigUpdate('patient_age', Number(e.target.value))}
                />
              </div>

              {/* Check-in Schedule Panel */}
              <div className="space-y-3">
                <div className="flex items-center gap-2 text-gray-900 font-medium">
                  <Clock className="w-5 h-5 text-gray-400" />
                  Check-in Schedule
                </div>
                <p className="text-sm text-gray-500">How often should we ask for a manual check-in?</p>
                <select 
                  className="w-full rounded-lg border-gray-300 border p-2.5 text-sm focus:ring-pb-500 focus:border-pb-500"
                  value={localConfig.check_in_interval_hours || 0}
                  onChange={(e) => handleConfigUpdate('check_in_interval_hours', parseInt(e.target.value))}
                >
                  <option value={0}>Disabled</option>
                  <option value={4}>Every 4 hours</option>
                  <option value={6}>Every 6 hours</option>
                  <option value={8}>Every 8 hours</option>
                  <option value={12}>Every 12 hours</option>
                  <option value={24}>Every 24 hours</option>
                </select>
              </div>

              {/* Inactivity Timer Panel */}
              <div className="space-y-3">
                <div className="flex items-center gap-2 text-gray-900 font-medium">
                  <Timer className="w-5 h-5 text-gray-400" />
                  Inactivity Timer (Minutes)
                </div>
                <p className="text-sm text-gray-500">Alert if no device activity is detected for this duration.</p>
                <input 
                  type="number" 
                  min="0"
                  className="w-full rounded-lg border-gray-300 border p-2.5 text-sm focus:ring-pb-500 focus:border-pb-500"
                  value={localConfig.inactivity_threshold_minutes || ''}
                  onChange={(e) => setLocalConfig({...localConfig, inactivity_threshold_minutes: parseInt(e.target.value) || 0})}
                  onBlur={(e) => handleConfigUpdate('inactivity_threshold_minutes', parseInt(e.target.value) || 0)}
                />
              </div>

              {/* Fall Detection Panel */}
              <div className="space-y-3">
                <div className="flex items-center gap-2 text-gray-900 font-medium">
                  <HeartPulse className="w-5 h-5 text-gray-400" />
                  Fall Detection
                </div>
                <p className="text-sm text-gray-500">Enable algorithmic fall detection using wearable data.</p>
                <div className="flex items-center h-[42px]">
                  <label className="relative inline-flex items-center cursor-pointer">
                    <input 
                      type="checkbox" 
                      className="sr-only peer" 
                      checked={localConfig.fall_detection_enabled}
                      onChange={(e) => handleConfigUpdate('fall_detection_enabled', e.target.checked)}
                    />
                    <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-pb-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-pb-500"></div>
                  </label>
                </div>
              </div>

              {/* Geolocation Mode */}
              <div className="space-y-3">
                <div className="flex items-center gap-2 text-gray-900 font-medium">
                  <Navigation className="w-5 h-5 text-gray-400" />
                  Geolocation Mode
                </div>
                <p className="text-sm text-gray-500">When should your location be shared with caregivers?</p>
                <select 
                  className="w-full rounded-lg border-gray-300 border p-2.5 text-sm focus:ring-pb-500 focus:border-pb-500"
                  value={localConfig.geolocation_mode}
                  onChange={(e) => handleConfigUpdate('geolocation_mode', e.target.value as GeolocationMode)}
                >
                  <option value="OFF">Off</option>
                  <option value="EMERGENCY_ONLY">Emergency Only</option>
                  <option value="ALWAYS_ON">Always On</option>
                </select>
              </div>
            </div>
          </>
        )}
      </div>

      {/* Emergency Contacts Panel */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden p-6 space-y-6">
        <h2 className="text-xl font-bold text-gray-900 flex items-center gap-2">
          <UserPlus className="w-6 h-6 text-pb-500" />
          Emergency Contacts
        </h2>
        <p className="text-gray-600 text-sm">
          Add up to five contacts in notification order. Alerts include a secure link to acknowledge an event. Email is optional.
        </p>
        
        <div className="space-y-4">
          {contacts.map(contact => (
            <div key={contact.id} className="flex items-center justify-between p-4 border border-gray-100 rounded-xl bg-gray-50">
              <div>
                <div className="font-semibold text-gray-900">{contact.name}</div>
                <div className="text-sm text-gray-500">{contact.relationship} • {contact.phone}{contact.email ? ` • ${contact.email}` : ''}</div>
              </div>
              <div className="flex items-center gap-4">
                <span className="text-xs font-medium px-2 py-1 bg-gray-200 text-gray-700 rounded-full">
                  Priority {contact.priority}
                </span>
                <button 
                  onClick={() => deleteContact(contact.id)}
                  className="text-red-500 hover:text-red-700 p-2 rounded-lg hover:bg-red-50 transition-colors"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}

          {contacts.length === 0 && (
            <div className="text-center py-6 text-gray-500 border border-dashed border-gray-200 rounded-xl">
              No emergency contacts added yet.
            </div>
          )}
        </div>

        <form onSubmit={handleAddContact} className="mt-6 border-t border-gray-100 pt-6">
          <h3 className="text-sm font-semibold text-gray-900 mb-4">Add New Contact</h3>
          {contactError && <div role="alert" className="mb-4 p-3 text-sm text-red-700 bg-red-50 rounded-lg">{contactError}</div>}
          {contacts.length >= 5 ? <p className="text-sm text-gray-500">All five contact slots are in use.</p> : (
          <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <input 
              type="text" 
              placeholder="Name" 
              required
              className="rounded-lg border-gray-300 border p-2.5 text-sm"
              value={newContact.name}
              onChange={e => setNewContact({...newContact, name: e.target.value})}
            />
            <input 
              type="tel" 
              placeholder="WhatsApp phone (+country code)" 
              required
              className="rounded-lg border-gray-300 border p-2.5 text-sm"
              value={newContact.phone}
              onChange={e => setNewContact({...newContact, phone: e.target.value})}
            />
            <input 
              type="email"
              placeholder="Email (optional)"
              className="rounded-lg border-gray-300 border p-2.5 text-sm"
              value={newContact.email}
              onChange={e => setNewContact({...newContact, email: e.target.value})}
            />
            <input 
              type="text" 
              placeholder="Relationship (e.g. Daughter)" 
              required
              className="rounded-lg border-gray-300 border p-2.5 text-sm"
              value={newContact.relationship}
              onChange={e => setNewContact({...newContact, relationship: e.target.value})}
            />
            <select
              className="rounded-lg border-gray-300 border p-2.5 text-sm"
              value={newContact.priority}
              onChange={e => setNewContact({...newContact, priority: parseInt(e.target.value)})}
            >
              {[1, 2, 3, 4, 5].filter(priority => !contacts.some(contact => contact.priority === priority)).map(priority => (
                <option key={priority} value={priority}>Priority {priority}</option>
              ))}
            </select>
          </div>
          <button 
            type="submit"
            className="mt-4 w-full sm:w-auto px-6 py-2.5 bg-pb-500 hover:bg-pb-600 text-white text-sm font-medium rounded-lg transition-colors"
          >
            Add Contact
          </button>
          </>
          )}
        </form>
      </div>
    </div>
  );
}
