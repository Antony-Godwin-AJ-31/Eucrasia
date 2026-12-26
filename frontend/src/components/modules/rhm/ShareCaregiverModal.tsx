'use client';

import React, { useState, useEffect } from 'react';
import { useParams } from 'next/navigation';
import { QRCodeSVG } from 'qrcode.react';
import {
  Share2,
  QrCode,
  Copy,
  Check,
  KeyRound,
  X,
  RefreshCw,
  UserPlus,
  Clock,
} from 'lucide-react';
import { generatePairingPin, addContact as addEmergencyContact } from '@/lib/api/rhm';

export default function ShareCaregiverModal({
  isOpen,
  onClose,
  onPairedOrContactAdded,
}: {
  isOpen: boolean;
  onClose: () => void;
  onPairedOrContactAdded?: () => void;
}) {
  const params = useParams();
  const locale = (params?.locale as string) || 'en';

  const [pin, setPin] = useState<string | null>(null);
  const [patientId, setPatientId] = useState<string>('');
  const [expiresSeconds, setExpiresSeconds] = useState<number>(900);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copiedLink, setCopiedLink] = useState(false);
  const [copiedPin, setCopiedPin] = useState(false);

  // Quick Emergency Contact form
  const [contactName, setContactName] = useState('');
  const [contactEmail, setContactEmail] = useState('');
  const [contactPhone, setContactPhone] = useState('');
  const [contactRel, setContactRel] = useState('Family Caregiver');
  const [savingContact, setSavingContact] = useState(false);
  const [contactMessage, setContactMessage] = useState<string | null>(null);

  const baseUrl = typeof window !== 'undefined' ? window.location.origin : '';
  const directLink = pin
    ? `${baseUrl}/${locale}/rhm/caregiver?pin=${encodeURIComponent(pin)}`
    : `${baseUrl}/${locale}/rhm/caregiver`;

  const handleGeneratePin = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await generatePairingPin();
      setPin(data.pin);
      setPatientId(data.patient_id);
      setExpiresSeconds(data.expires_in_seconds || 900);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Could not generate pairing code. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    if (isOpen && !pin) {
      void handleGeneratePin();
    }
  }, [isOpen]);

  useEffect(() => {
    if (!isOpen || !pin || expiresSeconds <= 0) return;
    const t = setInterval(() => {
      setExpiresSeconds((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(t);
  }, [isOpen, pin, expiresSeconds]);

  const handleAddContact = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!contactName.trim() || !contactPhone.trim()) return;
    setSavingContact(true);
    setContactMessage(null);
    try {
      await addEmergencyContact({
        name: contactName.trim(),
        email: contactEmail.trim() || undefined,
        phone: contactPhone.trim(),
        relationship: contactRel.trim() || 'Family',
        priority: 1,
        is_enabled: true,
      });
      setContactMessage('Caregiver added as emergency contact.');
      setContactName('');
      setContactEmail('');
      setContactPhone('');
      if (onPairedOrContactAdded) onPairedOrContactAdded();
    } catch (err: any) {
      setContactMessage(err?.response?.data?.detail || 'Could not save emergency contact (priority 1 may already exist).');
    } finally {
      setSavingContact(false);
    }
  };

  if (!isOpen) return null;

  const mins = Math.floor(expiresSeconds / 60);
  const secs = expiresSeconds % 60;

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-4 overflow-y-auto">
      <div className="bg-white border border-slate-200 rounded-2xl max-w-lg w-full p-6 text-slate-900 shadow-xl relative my-8">
        <button
          onClick={onClose}
          className="absolute top-4 right-4 text-slate-400 hover:text-slate-700 p-1 rounded-lg hover:bg-slate-100"
          aria-label="Close modal"
        >
          <X className="w-5 h-5" />
        </button>

        <div className="flex items-center gap-3 mb-5">
          <div className="p-2.5 bg-teal-50 text-teal-700 rounded-xl border border-teal-200">
            <Share2 className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-lg font-bold text-slate-900">Pair a Caregiver</h2>
            <p className="text-xs text-slate-500">
              Mandatory linkage: Connect a family member or caregiver to monitor vitals and safety alerts.
            </p>
          </div>
        </div>

        {error && (
          <div className="mb-4 p-3 bg-rose-50 border border-rose-200 text-rose-800 text-xs rounded-xl">
            {error}
          </div>
        )}

        {/* Pairing Code */}
        <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 mb-4 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <KeyRound className="w-5 h-5 text-teal-700 shrink-0" />
            <div>
              <div className="text-xs text-slate-500 font-medium flex items-center gap-1.5">
                6-Character Pairing Code
                {pin && (
                  <span className="inline-flex items-center gap-1 text-[11px] font-mono text-amber-700 bg-amber-50 px-1.5 py-0.5 rounded border border-amber-200">
                    <Clock className="w-3 h-3" /> {mins}:{secs.toString().padStart(2, '0')}
                  </span>
                )}
              </div>
              <div className="text-2xl font-bold font-mono tracking-widest text-slate-900 mt-0.5">
                {isLoading ? 'Generating...' : pin || '------'}
              </div>
              {patientId && (
                <div className="text-[11px] text-slate-500 font-mono">
                  Session: {patientId.slice(0, 8)}
                </div>
              )}
            </div>
          </div>

          <div className="flex gap-1.5">
            <button
              type="button"
              onClick={handleGeneratePin}
              disabled={isLoading}
              className="p-2 bg-white border border-slate-300 hover:bg-slate-100 rounded-lg text-slate-700"
              title="Generate fresh pairing code"
            >
              <RefreshCw className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`} />
            </button>
            <button
              type="button"
              disabled={!pin}
              onClick={() => {
                if (pin) {
                  navigator.clipboard.writeText(pin);
                  setCopiedPin(true);
                  setTimeout(() => setCopiedPin(false), 2000);
                }
              }}
              className="px-3 py-2 bg-teal-700 hover:bg-teal-800 text-white text-xs font-semibold rounded-lg inline-flex items-center gap-1.5 disabled:opacity-50"
            >
              {copiedPin ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
              {copiedPin ? 'Copied' : 'Copy Code'}
            </button>
          </div>
        </div>

        {/* QR Code */}
        {pin && (
          <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 flex flex-col sm:flex-row items-center gap-4 mb-4">
            <div className="bg-white p-2 rounded-lg border border-slate-200 shrink-0">
              <QRCodeSVG value={directLink} size={112} level="M" />
            </div>
            <div className="space-y-2 text-center sm:text-left">
              <div className="text-xs font-semibold text-slate-700 flex items-center justify-center sm:justify-start gap-1.5">
                <QrCode className="w-4 h-4 text-teal-700" /> Direct Caregiver Link
              </div>
              <p className="text-xs text-slate-600">
                Caregiver opens this link on their phone, signs in with Gmail, and is paired automatically.
              </p>
              <button
                type="button"
                onClick={() => {
                  navigator.clipboard.writeText(directLink);
                  setCopiedLink(true);
                  setTimeout(() => setCopiedLink(false), 2000);
                }}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-white border border-slate-300 hover:bg-slate-100 rounded-lg text-xs font-semibold text-slate-800"
              >
                {copiedLink ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
                {copiedLink ? 'Invite Link Copied' : 'Copy Pairing Link'}
              </button>
            </div>
          </div>
        )}

        {/* Direct Caregiver Contact Invite */}
        <form onSubmit={handleAddContact} className="border-t border-slate-200 pt-4 space-y-3">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-600">
            <UserPlus className="w-4 h-4 text-teal-700" /> Or Link by Caregiver Contact / Email
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <input
              type="text"
              placeholder="Caregiver Name *"
              required
              value={contactName}
              onChange={(e) => setContactName(e.target.value)}
              className="px-3 py-2 bg-white border border-slate-300 rounded-lg text-xs text-slate-900"
            />
            <input
              type="text"
              placeholder="Phone (+91...) *"
              required
              value={contactPhone}
              onChange={(e) => setContactPhone(e.target.value)}
              className="px-3 py-2 bg-white border border-slate-300 rounded-lg text-xs text-slate-900"
            />
            <input
              type="email"
              placeholder="Caregiver Gmail (for portal access)"
              value={contactEmail}
              onChange={(e) => setContactEmail(e.target.value)}
              className="px-3 py-2 bg-white border border-slate-300 rounded-lg text-xs text-slate-900"
            />
            <input
              type="text"
              placeholder="Relationship"
              value={contactRel}
              onChange={(e) => setContactRel(e.target.value)}
              className="px-3 py-2 bg-white border border-slate-300 rounded-lg text-xs text-slate-900"
            />
          </div>
          {contactMessage && (
            <p className="text-xs font-medium text-teal-800 bg-teal-50 border border-teal-200 px-3 py-2 rounded-lg">
              {contactMessage}
            </p>
          )}
          <div className="flex justify-end">
            <button
              type="submit"
              disabled={savingContact}
              className="px-4 py-2 bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold rounded-lg disabled:opacity-50"
            >
              {savingContact ? 'Saving...' : 'Add & Link Caregiver'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
