'use client';

import React, { useEffect, useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import Link from 'next/link';
import {
  FileText,
  ArrowRight,
  Stethoscope,
  Pill,
  Truck,
  CheckCircle2,
  ClipboardCheck,
} from 'lucide-react';
import { getMyPrescriptions, PatientPrescriptionOut } from '@/lib/api/pharmacy';

export default function MyPrescriptionsPage() {
  const params = useParams();
  const locale = (params?.locale as string) || 'en';
  const router = useRouter();

  const [prescriptions, setPrescriptions] = useState<PatientPrescriptionOut[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const data = await getMyPrescriptions();
        setPrescriptions(data);
      } catch (err) {
        console.error('Failed to fetch prescriptions:', err);
      } finally {
        setLoading(false);
      }
    };
    void load();
  }, []);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 pb-24">
      <div className="max-w-4xl mx-auto px-4 md:px-8 py-8 space-y-6">
        <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-teal-700 mb-1">
              Practitioner to Pharmacy Linkage
            </p>
            <h1 className="text-2xl font-bold text-slate-900">My Prescriptions</h1>
            <p className="text-sm text-slate-600 mt-0.5">
              Prescriptions issued during clinical review can be ordered directly for doorstep delivery.
            </p>
          </div>
          <div className="flex gap-2">
            <Link
              href={`/${locale}/pharmacy`}
              className="px-4 py-2 bg-white border border-slate-300 hover:bg-slate-50 text-slate-800 rounded-xl text-xs font-semibold"
            >
              Browse Medicine Catalog
            </Link>
            <Link
              href={`/${locale}/pharmacy/orders`}
              className="px-4 py-2 bg-teal-700 hover:bg-teal-800 text-white rounded-xl text-xs font-semibold"
            >
              My Orders
            </Link>
          </div>
        </div>

        {loading ? (
          <div className="space-y-4">
            {[1, 2].map((i) => (
              <div key={i} className="h-36 bg-white border border-slate-200 rounded-2xl animate-pulse" />
            ))}
          </div>
        ) : prescriptions.length === 0 ? (
          <div className="bg-white border border-slate-200 rounded-2xl p-10 text-center space-y-4 shadow-sm">
            <div className="w-12 h-12 rounded-full bg-slate-100 text-slate-500 mx-auto flex items-center justify-center">
              <FileText className="w-6 h-6" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-900">No Active Prescriptions Found</h2>
              <p className="text-xs text-slate-600 max-w-md mx-auto mt-1">
                When a practitioner reviews your health assessment and chooses to prescribe medication, it appears here automatically. Non-prescription OTC medicines do not require a prescription.
              </p>
            </div>
            <div className="flex flex-wrap justify-center gap-3 pt-2">
              <button
                onClick={() => router.push(`/${locale}/assessment/flow`)}
                className="inline-flex items-center gap-1.5 px-4 py-2 bg-teal-700 hover:bg-teal-800 text-white rounded-xl text-xs font-semibold"
              >
                <ClipboardCheck className="w-4 h-4" /> Start Clinical Assessment
              </button>
              <button
                onClick={() => router.push(`/${locale}/pharmacy`)}
                className="inline-flex items-center gap-1.5 px-4 py-2 bg-white border border-slate-300 hover:bg-slate-50 text-slate-800 rounded-xl text-xs font-semibold"
              >
                <Pill className="w-4 h-4" /> Order Non-Rx OTC Medicines
              </button>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            {prescriptions.map((rx) => (
              <div
                key={rx.id}
                className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-4"
              >
                <div className="flex flex-wrap justify-between items-start gap-3 border-b border-slate-200 pb-3">
                  <div>
                    <div className="flex items-center gap-2 text-xs text-slate-500 font-mono">
                      <span>RX #{rx.id.substring(0, 8).toUpperCase()}</span>
                      <span>|</span>
                      <span>
                        Issued {rx.issued_at ? new Date(rx.issued_at).toLocaleDateString() : 'Recently'}
                      </span>
                    </div>
                    <div className="flex items-center gap-1.5 text-sm font-bold text-slate-900 mt-1">
                      <Stethoscope className="w-4 h-4 text-teal-700" />
                      <span>Prescribed by {rx.practitioner_name}</span>
                    </div>
                  </div>
                  <span
                    className={`px-2.5 py-0.5 rounded-full text-xs font-semibold border ${
                      rx.status === 'ACTIVE'
                        ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                        : 'bg-slate-100 text-slate-600 border-slate-200'
                    }`}
                  >
                    {rx.status}
                  </span>
                </div>

                <div className="space-y-2">
                  {rx.items.map((item) => (
                    <div
                      key={item.id}
                      className="flex justify-between items-center bg-slate-50 border border-slate-200 p-3 rounded-xl text-sm"
                    >
                      <div>
                        <span className="font-semibold text-slate-900">{item.medication_name}</span>
                        <p className="text-xs text-slate-600 mt-0.5">
                          {item.dosage} | {item.frequency} | {item.duration_days} days
                        </p>
                      </div>
                      <span className="font-mono text-xs font-semibold text-slate-700">
                        Qty: {item.quantity}
                      </span>
                    </div>
                  ))}
                </div>

                {rx.notes && (
                  <p className="text-xs text-slate-600 bg-blue-50 border border-blue-200 p-3 rounded-xl">
                    Clinician Note: {rx.notes}
                  </p>
                )}

                <div className="flex flex-wrap justify-between items-center gap-3 pt-2">
                  {rx.order ? (
                    <div className="flex items-center gap-2 text-xs text-emerald-800 font-semibold">
                      <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                      <span>
                        Order placed ({rx.order.status.replace(/_/g, ' ')})
                        {rx.order.pharmacy_name ? ` via ${rx.order.pharmacy_name}` : ''}
                      </span>
                    </div>
                  ) : (
                    <span className="text-xs text-slate-500">
                      Ready to fulfill via Eucrasia Medicine Delivery
                    </span>
                  )}

                  {rx.order ? (
                    <button
                      onClick={() => router.push(`/${locale}/pharmacy/order/${rx.order!.order_id}`)}
                      className="inline-flex items-center gap-1.5 px-4 py-2 bg-blue-700 hover:bg-blue-800 text-white rounded-xl text-xs font-semibold"
                    >
                      <Truck className="w-3.5 h-3.5" /> Track Live Delivery
                    </button>
                  ) : (
                    <button
                      onClick={() =>
                        router.push(`/${locale}/pharmacy/${rx.id}?consultationId=${rx.consultation_id}`)
                      }
                      className="inline-flex items-center gap-1.5 px-4 py-2 bg-teal-700 hover:bg-teal-800 text-white rounded-xl text-xs font-semibold"
                    >
                      Order Medicines <ArrowRight className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
