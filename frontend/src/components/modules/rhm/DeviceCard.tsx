'use client';

import React from 'react';
import { Battery, BatteryFull, BatteryLow, BatteryMedium, Cpu, Settings, Trash2, Wifi, WifiOff } from 'lucide-react';
import { Badge, Button } from '@/components/ui';

export interface RHMDevice {
  id: string;
  name?: string;
  device_name?: string;
  type?: string;
  device_type?: string;
  batteryLevel?: number | null;
  battery_level?: number | null;
  connectionState?: 'CONNECTED' | 'DISCONNECTED' | 'SYNCING' | string;
  connection_state?: string;
  lastSync?: string | null;
  last_sync_at?: string | null;
}

export interface DeviceCardProps {
  device: RHMDevice;
  onRemove?: (id: string) => void;
  onSettings?: (id: string) => void;
}

export const DeviceCard: React.FC<DeviceCardProps> = ({ device, onRemove, onSettings }) => {
  const displayName = device.name || device.device_name || 'Connected Sensor';
  const displayType = (device.type || device.device_type || 'WEARABLE').replace(/_/g, ' ').toLowerCase();
  const battery = device.batteryLevel ?? device.battery_level ?? null;
  const connState = (device.connectionState || device.connection_state || 'DISCONNECTED').toUpperCase();
  const lastSync = device.lastSync ?? device.last_sync_at ?? null;

  const getBatteryIcon = (level: number | null) => {
    if (level === null) return <Battery className="w-4 h-4 text-slate-400" />;
    if (level > 80) return <BatteryFull className="w-4 h-4 text-emerald-600" />;
    if (level > 30) return <BatteryMedium className="w-4 h-4 text-amber-600" />;
    return <BatteryLow className="w-4 h-4 text-red-600" />;
  };

  const isConnected = connState === 'CONNECTED';

  return (
    <div className="bg-white rounded-xl p-5 border border-slate-200 shadow-sm flex flex-col space-y-4">
      <div className="flex justify-between items-start gap-2">
        <div className="flex items-center space-x-3">
          <div className="p-2.5 bg-teal-50 border border-teal-100 rounded-lg">
            <Cpu className="w-5 h-5 text-teal-700" />
          </div>
          <div>
            <h4 className="font-semibold text-slate-900 text-base">{displayName}</h4>
            <p className="text-xs text-slate-500 capitalize">{displayType}</p>
          </div>
        </div>
        <Badge
          variant={isConnected ? 'default' : 'secondary'}
          className={
            isConnected
              ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
              : 'bg-slate-100 text-slate-600 border border-slate-200'
          }
        >
          {isConnected ? (
            <span className="flex items-center gap-1"><Wifi className="w-3 h-3" /> Connected</span>
          ) : (
            <span className="flex items-center gap-1"><WifiOff className="w-3 h-3" /> {connState.toLowerCase()}</span>
          )}
        </Badge>
      </div>

      <div className="grid grid-cols-2 gap-4 pt-3 border-t border-slate-100">
        <div className="flex flex-col space-y-1">
          <span className="text-[11px] text-slate-500 uppercase tracking-wider font-semibold">Battery</span>
          <div className="flex items-center space-x-1.5">
            {getBatteryIcon(battery)}
            <span className="text-sm font-medium font-mono text-slate-800">
              {battery !== null ? `${battery}%` : '--'}
            </span>
          </div>
        </div>
        <div className="flex flex-col space-y-1">
          <span className="text-[11px] text-slate-500 uppercase tracking-wider font-semibold">Last sync</span>
          <span className="text-xs font-medium text-slate-700 truncate">
            {lastSync ? new Date(lastSync).toLocaleString() : 'Not synced yet'}
          </span>
        </div>
      </div>

      {(onSettings || onRemove) && (
        <div className="flex justify-end space-x-2 pt-2">
          {onSettings && (
            <Button
              variant="secondary"
              size="sm"
              onClick={() => onSettings(device.id)}
              className="border-slate-200 text-slate-700 hover:bg-slate-100"
            >
              <Settings className="w-3.5 h-3.5 mr-1.5" />
              Settings
            </Button>
          )}
          {onRemove && (
            <Button
              variant="secondary"
              size="sm"
              onClick={() => onRemove(device.id)}
              className="border-red-200 text-red-600 hover:bg-red-50"
            >
              <Trash2 className="w-3.5 h-3.5 mr-1.5" />
              Remove
            </Button>
          )}
        </div>
      )}
    </div>
  );
};
