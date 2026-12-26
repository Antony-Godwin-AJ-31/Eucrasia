"use client";

import React, { useState } from 'react';
import {
  Smartphone,
  Upload,
  CheckCircle2,
  Copy,
  KeyRound,
  FileSpreadsheet,
  Loader2,
  ArrowRight,
  AlertCircle,
} from 'lucide-react';
import { QRCodeSVG } from 'qrcode.react';
import { rhmApi } from '@/lib/api/rhm';

interface HealthPlatformConnectProps {
  onComplete?: () => void;
  initialMode?: 'bridge' | 'import';
}

export default function HealthPlatformConnect({
  onComplete,
  initialMode = 'bridge',
}: HealthPlatformConnectProps) {
  const [subTab, setSubTab] = useState<'bridge' | 'import'>(initialMode);
  const [platform, setPlatform] = useState<'ios' | 'android'>('android');
  const [deviceLabel, setDeviceLabel] = useState('My Phone Health Sync');
  const [bridgeCreds, setBridgeCreds] = useState<{
    device_id: string;
    ingest_token: string;
    webhook_url: string;
    sample_payload: any;
  } | null>(null);
  const [loadingBridge, setLoadingBridge] = useState(false);
  const [copied, setCopied] = useState(false);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [importResult, setImportResult] = useState<{
    imported_count: number;
    parsed_count: number;
    vital_types: Record<string, number>;
    message: string;
  } | null>(null);
  const [errorMsg, setErrorMsg] = useState('');

  const handleGenerateBridge = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoadingBridge(true);
    setErrorMsg('');
    try {
      const device = await rhmApi.addDevice({
        device_name: deviceLabel.trim() || (platform === 'ios' ? 'Apple Health Bridge' : 'Health Connect Bridge'),
        device_type: 'SMARTWATCH',
        device_category: 'WEARABLE',
        integration_type: 'HEALTH_PLATFORM',
        manufacturer: platform === 'ios' ? 'Apple Inc.' : 'Android Health Connect',
        model: platform === 'ios' ? 'iOS Shortcuts Bridge' : 'Health Connect Webhook',
      });
      const creds = await rhmApi.generateDeviceIngestToken(device.id);
      setBridgeCreds(creds);
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || 'Failed to generate device bridge credentials.');
    } finally {
      setLoadingBridge(false);
    }
  };

  const handleCopyToken = async () => {
    if (!bridgeCreds) return;
    await navigator.clipboard.writeText(bridgeCreds.ingest_token);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleFileImport = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) return;
    setUploading(true);
    setErrorMsg('');
    setImportResult(null);
    try {
      const res = await rhmApi.importHealthExport(selectedFile);
      setImportResult(res);
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || 'Failed to import health export file.');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-6">
      {/* Sub-navigation */}
      <div className="flex bg-slate-100 p-1 rounded-xl">
        <button
          type="button"
          onClick={() => { setSubTab('bridge'); setErrorMsg(''); }}
          className={`flex-1 py-2.5 px-4 rounded-lg text-xs font-semibold flex items-center justify-center gap-2 transition-colors ${
            subTab === 'bridge' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          <Smartphone className="w-4 h-4 text-teal-700" />
          <span>Phone Apps Live Bridge (iOS / Android)</span>
        </button>
        <button
          type="button"
          onClick={() => { setSubTab('import'); setErrorMsg(''); }}
          className={`flex-1 py-2.5 px-4 rounded-lg text-xs font-semibold flex items-center justify-center gap-2 transition-colors ${
            subTab === 'import' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          <Upload className="w-4 h-4 text-blue-700" />
          <span>Import Health Export (XML / JSON / CSV)</span>
        </button>
      </div>

      {errorMsg && (
        <div className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-800 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {subTab === 'bridge' && (
        <div className="space-y-5">
          <div className="space-y-1">
            <h3 className="text-lg font-bold text-slate-900">
              Sync Directly From Phone Health Applications
            </h3>
            <p className="text-xs text-slate-600 leading-relaxed">
              Web browsers cannot directly read native Apple HealthKit or Android Health Connect databases. Generate a revocable device webhook token below to push real metrics from <strong>Apple Shortcuts (iOS)</strong>, <strong>Health Connect / Tasker / HTTP Shortcuts (Android)</strong>, or any custom companion app on your phone.
            </p>
          </div>

          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setPlatform('android')}
              className={`px-4 py-2 rounded-lg text-xs font-semibold border transition-colors ${
                platform === 'android'
                  ? 'bg-teal-50 border-teal-700 text-teal-800'
                  : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'
              }`}
            >
              Android (Health Connect / Samsung / Fitbit)
            </button>
            <button
              type="button"
              onClick={() => setPlatform('ios')}
              className={`px-4 py-2 rounded-lg text-xs font-semibold border transition-colors ${
                platform === 'ios'
                  ? 'bg-slate-900 border-slate-900 text-white'
                  : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'
              }`}
            >
              iPhone / Apple Watch (Apple Health Shortcuts)
            </button>
          </div>

          {!bridgeCreds ? (
            <form onSubmit={handleGenerateBridge} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                  Device / App Bridge Name
                </label>
                <input
                  type="text"
                  value={deviceLabel}
                  onChange={(e) => setDeviceLabel(e.target.value)}
                  required
                  placeholder="e.g. Pixel Watch via Health Connect"
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-sm text-slate-900 focus:outline-none focus:border-teal-600 focus:bg-white"
                />
              </div>

              <button
                type="submit"
                disabled={loadingBridge}
                className="inline-flex items-center gap-2 px-5 py-3 bg-teal-700 hover:bg-teal-800 text-white text-sm font-semibold rounded-xl transition-colors disabled:opacity-50"
              >
                {loadingBridge ? <Loader2 className="w-4 h-4 animate-spin" /> : <KeyRound className="w-4 h-4" />}
                <span>Generate Phone Bridge Webhook & Token</span>
              </button>
            </form>
          ) : (
            <div className="bg-slate-50 border border-slate-200 rounded-2xl p-5 space-y-5">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-emerald-700 font-semibold text-sm">
                  <CheckCircle2 className="w-5 h-5" />
                  <span>Device Bridge Token Active (shown once)</span>
                </div>
                <button
                  type="button"
                  onClick={() => setBridgeCreds(null)}
                  className="text-xs font-semibold text-slate-500 hover:text-slate-800"
                >
                  Create Another
                </button>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-12 gap-5 items-center">
                <div className="md:col-span-8 space-y-3">
                  <div>
                    <div className="text-[11px] font-semibold uppercase text-slate-500">POST Webhook URL</div>
                    <code className="block mt-1 p-2.5 bg-white border border-slate-200 rounded-lg text-xs font-mono text-slate-800 break-all">
                      {bridgeCreds.webhook_url}
                    </code>
                  </div>

                  <div>
                    <div className="text-[11px] font-semibold uppercase text-slate-500">Header: X-Device-Token</div>
                    <div className="mt-1 flex gap-2">
                      <code className="flex-1 p-2.5 bg-white border border-slate-200 rounded-lg text-xs font-mono text-slate-900 break-all">
                        {bridgeCreds.ingest_token}
                      </code>
                      <button
                        type="button"
                        onClick={() => void handleCopyToken()}
                        className="px-3 bg-white border border-slate-300 hover:bg-slate-100 rounded-lg text-xs font-semibold text-slate-700 flex items-center gap-1"
                      >
                        <Copy className="w-3.5 h-3.5" />
                        <span>{copied ? 'Copied' : 'Copy'}</span>
                      </button>
                    </div>
                  </div>
                </div>

                <div className="md:col-span-4 flex flex-col items-center bg-white p-3 rounded-xl border border-slate-200">
                  <QRCodeSVG
                    value={JSON.stringify({
                      url: bridgeCreds.webhook_url,
                      token: bridgeCreds.ingest_token,
                    })}
                    size={128}
                  />
                  <span className="mt-2 text-[11px] text-slate-500 text-center">
                    Scan in mobile companion app
                  </span>
                </div>
              </div>

              <div>
                <div className="text-[11px] font-semibold uppercase text-slate-500 mb-1.5">
                  {platform === 'ios'
                    ? 'Apple Shortcuts Setup ("Get Contents of URL" -> Method: POST)'
                    : 'Android Health Connect / Tasker / HTTP Shortcuts JSON Body'}
                </div>
                <pre className="p-3 bg-slate-900 text-slate-100 rounded-xl text-[11px] font-mono overflow-x-auto">
                  {JSON.stringify(bridgeCreds.sample_payload, null, 2)}
                </pre>
              </div>

              {onComplete && (
                <button
                  type="button"
                  onClick={onComplete}
                  className="inline-flex items-center gap-2 px-5 py-2.5 bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold rounded-xl"
                >
                  <span>Return to Health Monitor</span>
                  <ArrowRight className="w-4 h-4" />
                </button>
              )}
            </div>
          )}
        </div>
      )}

      {subTab === 'import' && (
        <form onSubmit={handleFileImport} className="space-y-5">
          <div>
            <h3 className="text-lg font-bold text-slate-900">Import Real Exported App Data</h3>
            <p className="text-xs text-slate-600 mt-1">
              Upload your real health export archive directly from your phone: Apple Health (<code>export.xml</code> or <code>export.zip</code>), Google Fit / Health Connect (<code>.json</code> or <code>.csv</code>), Samsung Health (<code>.csv</code>), or any clinical vitals CSV.
            </p>
          </div>

          <label className="block border-2 border-dashed border-slate-300 hover:border-teal-600 rounded-2xl p-6 text-center cursor-pointer bg-slate-50/70 transition-colors">
            <FileSpreadsheet className="w-8 h-8 text-teal-700 mx-auto mb-2" />
            <div className="text-sm font-semibold text-slate-800">
              {selectedFile ? selectedFile.name : 'Choose XML, ZIP, JSON, or CSV Health Export'}
            </div>
            <div className="text-xs text-slate-500 mt-1">
              {selectedFile
                ? `${(selectedFile.size / 1024).toFixed(1)} KB selected`
                : 'Maximum 25 MB per upload. Up to 500 recent readings imported per batch.'}
            </div>
            <input
              type="file"
              accept=".xml,.zip,.json,.csv"
              onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
              className="hidden"
            />
          </label>

          <button
            type="submit"
            disabled={!selectedFile || uploading}
            className="inline-flex items-center gap-2 px-5 py-3 bg-blue-700 hover:bg-blue-800 text-white text-sm font-semibold rounded-xl transition-colors disabled:opacity-50"
          >
            {uploading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Upload className="w-4 h-4" />}
            <span>{uploading ? 'Parsing & Importing Vitals...' : 'Import Health Records'}</span>
          </button>

          {importResult && (
            <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 space-y-2">
              <div className="flex items-center gap-2 text-emerald-800 font-semibold text-sm">
                <CheckCircle2 className="w-5 h-5" />
                <span>{importResult.message}</span>
              </div>
              <div className="flex flex-wrap gap-2 text-xs">
                {Object.entries(importResult.vital_types).map(([vt, count]) => (
                  <span key={vt} className="px-2.5 py-1 bg-white border border-emerald-200 rounded-lg text-emerald-900 font-medium">
                    {vt}: {count}
                  </span>
                ))}
              </div>
              {onComplete && (
                <button
                  type="button"
                  onClick={onComplete}
                  className="mt-2 inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-800 underline"
                >
                  <span>View imported readings on dashboard</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              )}
            </div>
          )}
        </form>
      )}
    </div>
  );
}
