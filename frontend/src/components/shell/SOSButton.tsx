'use client';

import React, { useState, useEffect } from 'react';
import { usePathname, useRouter } from 'next/navigation';
import { Phone, MapPin, Wifi, ShieldAlert } from 'lucide-react';
import { useTranslations } from 'next-intl';
import { syncLocation, triggerPatientSOS } from '@/lib/api/rhm';
import { useLocationStore } from '@/stores/locationStore';

export const SOSButton = () => {
  const pathname = usePathname() || '';
  const router = useRouter();
  const t = useTranslations('sos');
  const isTa = pathname.startsWith('/ta');
  const currentLocale = isTa ? 'ta' : 'en';
  const isEmergencyPage = pathname.includes('/emergency');

  const setLocation = useLocationStore((s) => s.setLocation);

  const [gpsStatus, setGpsStatus] = useState<'acquiring' | 'locked' | 'denied'>('acquiring');
  const [coords, setCoords] = useState<{ lat: number; lng: number; accuracy?: number } | null>(null);
  const [networkStatus, setNetworkStatus] = useState<'online' | 'offline'>('online');
  const [expanded, setExpanded] = useState(false);
  const [triggering, setTriggering] = useState(false);

  useEffect(() => {
    if (!navigator.geolocation) {
      setGpsStatus('denied');
      return;
    }
    const watchId = navigator.geolocation.watchPosition(
      (pos) => {
        setGpsStatus('locked');
        setCoords({
          lat: pos.coords.latitude,
          lng: pos.coords.longitude,
          accuracy: pos.coords.accuracy,
        });
        setLocation(pos.coords.latitude, pos.coords.longitude, {
          accuracy: pos.coords.accuracy,
          label: 'Current GPS Location',
          source: 'gps',
        });
      },
      (err) => {
        if (err.code === err.PERMISSION_DENIED) setGpsStatus('denied');
        else setGpsStatus('acquiring');
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 30000 }
    );
    return () => navigator.geolocation.clearWatch(watchId);
  }, [setLocation]);

  useEffect(() => {
    const handleOnline = () => setNetworkStatus('online');
    const handleOffline = () => setNetworkStatus('offline');
    setNetworkStatus(navigator.onLine ? 'online' : 'offline');
    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);
    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);

  const handleSOSClick = async () => {
    setTriggering(true);
    try {
      if (coords) {
        await syncLocation(coords.lat, coords.lng, coords.accuracy).catch(() => {});
      }
      await triggerPatientSOS(coords?.lat ?? null, coords?.lng ?? null).catch(() => {});
    } finally {
      setTriggering(false);
      const query = coords ? `?lat=${coords.lat}&lng=${coords.lng}` : '';
      router.push(`/${currentLocale}/emergency${query}`);
    }
  };

  if (isEmergencyPage) return null;

  return (
    <div className="fixed bottom-5 right-5 z-[100] flex flex-col items-end gap-2.5 md:bottom-7 md:right-7">
      {expanded && (
        <div
          onMouseEnter={() => setExpanded(true)}
          onMouseLeave={() => setExpanded(false)}
          className="flex flex-col gap-2 bg-white border border-slate-200 rounded-2xl p-4 shadow-xl min-w-[220px] text-slate-900"
        >
          <div className="border-b border-[#E5E0D5] pb-2">
            <div className="text-[11px] font-bold text-[#0F4C3A] uppercase tracking-wider">
              {t('system_status')}
            </div>
            <p className="text-[11px] text-slate-600 mt-0.5">
              Instant emergency escalation &amp; caregiver alert (112 / 108)
            </p>
          </div>

          <div className="flex items-center justify-between text-xs">
            <span className="inline-flex items-center gap-1.5 text-slate-700 font-medium">
              <MapPin className="w-3.5 h-3.5 text-teal-700" /> {t('gps')}
            </span>
            <span
              className={`font-semibold uppercase text-[10px] ${
                gpsStatus === 'locked'
                  ? 'text-emerald-700'
                  : gpsStatus === 'acquiring'
                    ? 'text-amber-700'
                    : 'text-rose-700'
              }`}
            >
              {gpsStatus === 'locked' ? t('locked') : gpsStatus === 'acquiring' ? t('acquiring') : t('denied')}
            </span>
          </div>

          <div className="flex items-center justify-between text-xs">
            <span className="inline-flex items-center gap-1.5 text-slate-700 font-medium">
              <Wifi className="w-3.5 h-3.5 text-teal-700" /> {t('network')}
            </span>
            <span
              className={`font-semibold uppercase text-[10px] ${
                networkStatus === 'online' ? 'text-emerald-700' : 'text-rose-700'
              }`}
            >
              {networkStatus === 'online' ? t('online') : t('offline')}
            </span>
          </div>

          <div className="border-t border-slate-200 pt-2.5 space-y-1.5">
            <a
              href="tel:112"
              className="flex items-center justify-center gap-1.5 w-full py-2 bg-rose-50 border border-rose-200 rounded-xl text-rose-800 text-xs font-bold hover:bg-rose-100"
            >
              <Phone className="w-3.5 h-3.5" /> Call 112 (Emergency)
            </a>
            <div className="grid grid-cols-2 gap-1.5">
              <a
                href="tel:108"
                className="flex items-center justify-center gap-1 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-slate-800 text-[11px] font-semibold hover:bg-slate-100"
              >
                <Phone className="w-3 h-3" /> 108 EMS
              </a>
              <a
                href="tel:102"
                className="flex items-center justify-center gap-1 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-slate-800 text-[11px] font-semibold hover:bg-slate-100"
              >
                <Phone className="w-3 h-3" /> 102
              </a>
            </div>
          </div>
        </div>
      )}

      <button
        type="button"
        disabled={triggering}
        onClick={handleSOSClick}
        onMouseEnter={() => setExpanded(true)}
        onMouseLeave={() => setExpanded(false)}
        onFocus={() => setExpanded(true)}
        onBlur={() => setExpanded(false)}
        className="relative w-14 h-14 rounded-full bg-rose-700 hover:bg-rose-800 border-2 border-white shadow-lg flex items-center justify-center text-white font-bold text-sm tracking-wider active:scale-95 transition-transform cursor-pointer"
        aria-label="Emergency SOS - Notify paired caregiver and open nearby hospitals"
        title="Emergency SOS"
      >
        {triggering ? <ShieldAlert className="w-5 h-5 animate-pulse" /> : 'SOS'}
      </button>
    </div>
  );
};
