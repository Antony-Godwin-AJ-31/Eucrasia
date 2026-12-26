"use client";

import React, { useEffect } from 'react';
import { useTranslations } from 'next-intl';
import { useRouter } from 'next/navigation';
import { useRHMStore } from '@/stores/rhmStore';
import { Plus, ArrowLeft, BluetoothConnected } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Spinner } from '@/components/ui/Spinner';
import { DeviceCard } from '@/components/modules/rhm/DeviceCard';
import { useBluetoothStore } from '@/stores/bluetoothStore';
import { bluetoothManager } from '@/lib/bluetooth/bluetoothManager';

export default function MyDevicesPage({ params: { locale } }: { params: { locale: string } }) {
  const t = useTranslations('rhm');
  const router = useRouter();

  const { devices, isDevicesLoading, fetchDevices, removeDevice } = useRHMStore();
  const bleStatus = useBluetoothStore((s) => s.status);
  const bleDeviceName = useBluetoothStore((s) => s.deviceName);

  useEffect(() => {
    fetchDevices();
  }, [fetchDevices]);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-center space-x-3">
            <button
              type="button"
              onClick={() => router.push(`/${locale}/rhm`)}
              className="p-2 text-slate-600 hover:bg-slate-200 rounded-lg transition-colors"
            >
              <ArrowLeft className="w-5 h-5" />
            </button>
            <div>
              <h1 className="text-2xl font-bold text-slate-900">{t('myDevices')}</h1>
              <p className="text-sm text-slate-600 mt-0.5">{t('manageConnectedDevices')}</p>
            </div>
          </div>
          <Button
            onClick={() => router.push(`/${locale}/rhm/devices/add`)}
            className="bg-teal-700 hover:bg-teal-800 text-white"
          >
            <Plus className="w-4 h-4 mr-2" />
            {t('addDevice')}
          </Button>
        </div>

        {bleStatus === 'connected' && bleDeviceName && (
          <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-xl flex items-center justify-between">
            <div className="flex items-center gap-2.5 text-sm font-semibold text-emerald-900">
              <BluetoothConnected className="w-5 h-5 text-emerald-700" />
              <span>Active browser Bluetooth stream: {bleDeviceName}</span>
            </div>
            <button
              type="button"
              onClick={() => bluetoothManager.disconnect()}
              className="text-xs font-semibold text-red-700 hover:underline"
            >
              Disconnect Stream
            </button>
          </div>
        )}

        {isDevicesLoading ? (
          <div className="py-20 flex justify-center">
            <Spinner className="w-8 h-8 text-teal-700" />
          </div>
        ) : devices && devices.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {devices.map((device: any) => (
              <DeviceCard
                key={device.id}
                device={device}
                onRemove={(id) => void removeDevice(id)}
              />
            ))}
          </div>
        ) : (
          <div className="py-16 text-center bg-white rounded-2xl border border-slate-200">
            <div className="mx-auto w-14 h-14 bg-slate-100 rounded-full flex items-center justify-center mb-4">
              <Plus className="w-7 h-7 text-slate-500" />
            </div>
            <h3 className="text-lg font-semibold text-slate-900 mb-1">{t('noDevicesYet')}</h3>
            <p className="text-sm text-slate-600 mb-6 max-w-sm mx-auto">{t('noDevicesDescription')}</p>
            <Button
              onClick={() => router.push(`/${locale}/rhm/devices/add`)}
              className="bg-teal-700 hover:bg-teal-800 text-white"
            >
              {t('addYourFirstDevice')}
            </Button>
          </div>
        )}
      </div>
    </div>
  );
}
