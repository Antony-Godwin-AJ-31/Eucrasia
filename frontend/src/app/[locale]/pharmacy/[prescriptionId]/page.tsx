'use client';

import React, { useEffect, useState } from 'react';
import { useParams, useRouter, useSearchParams } from 'next/navigation';
import {
  FileText,
  MapPin,
  CheckCircle2,
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  Stethoscope,
} from 'lucide-react';
import {
  validatePrescription,
  placeOrder,
  PrescriptionValidationResult,
  OrderOut,
} from '@/lib/api/pharmacy';

export default function PrescriptionCheckoutPage() {
  const params = useParams();
  const router = useRouter();
  const searchParams = useSearchParams();
  const locale = (params?.locale as string) || 'en';
  const prescriptionId = (params?.prescriptionId as string) || '';
  const consultationId = searchParams?.get('consultationId') || '';

  const [validation, setValidation] = useState<PrescriptionValidationResult | null>(null);
  const [validating, setValidating] = useState(true);
  const [deliveryAddress, setDeliveryAddress] = useState('');
  const [placing, setPlacing] = useState(false);
  const [order, setOrder] = useState<OrderOut | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!prescriptionId) return;
    const run = async () => {
      setValidating(true);
      try {
        const result = await validatePrescription(prescriptionId);
        setValidation(result);
        if (!result.is_valid) {
          setError(result.reason || 'Prescription is no longer active.');
        }
      } catch (e: any) {
        setError(e.response?.data?.detail || 'Failed to validate prescription.');
      } finally {
        setValidating(false);
      }
    };
    void run();
  }, [prescriptionId]);

  const handlePlaceOrder = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!validation || !deliveryAddress.trim()) return;
    setPlacing(true);
    setError(null);
    try {
      const result = await placeOrder({
        prescription_id: prescriptionId,
        consultation_id: consultationId || '00000000-0000-0000-0000-000000000000',
        delivery_address: deliveryAddress.trim(),
        items: validation.items.map((i) => ({
          medicine_id: i.medicine_id,
          medication_name: i.medication_name,
          dosage: i.dosage,
          quantity: i.quantity,
        })),
      });
      setOrder(result);
    } catch (e: any) {
      setError(e.response?.data?.detail || 'Failed to place prescription order.');
    } finally {
      setPlacing(false);
    }
  };

  if (validating) {
    return (
      <div className="min-h-screen bg-slate-50 p-6 md:p-12">
        <div className="max-w-2xl mx-auto bg-white border border-slate-200 rounded-2xl p-8 text-center text-sm text-slate-500">
          Validating clinician prescription...
        </div>
      </div>
    );
  }

  if (order) {
    return (
      <div className="min-h-screen bg-slate-50 py-12 px-4">
        <div className="max-w-xl mx-auto bg-white border border-emerald-200 rounded-2xl p-8 shadow-sm text-center space-y-5">
          <div className="w-14 h-14 rounded-full bg-emerald-50 text-emerald-700 mx-auto flex items-center justify-center">
            <CheckCircle2 className="w-8 h-8" />
          </div>
          <h1 className="text-2xl font-bold text-slate-900">Prescription Order Placed</h1>
          <p className="text-sm text-slate-600">
            Order #{order.id.substring(0, 8).toUpperCase()} has been matched with an Eucrasia pharmacy and delivery partner.
          </p>
          <div className="flex justify-center gap-3">
            <button
              onClick={() => router.push(`/${locale}/pharmacy/order/${order.id}`)}
              className="px-5 py-2.5 bg-teal-700 hover:bg-teal-800 text-white rounded-xl text-sm font-semibold inline-flex items-center gap-2"
            >
              Track Live Delivery <ArrowRight className="w-4 h-4" />
            </button>
            <button
              onClick={() => router.push(`/${locale}/pharmacy/orders`)}
              className="px-5 py-2.5 bg-white border border-slate-300 text-slate-800 rounded-xl text-sm font-semibold"
            >
              My Orders
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 pb-24">
      <div className="max-w-3xl mx-auto px-4 md:px-8 py-8 space-y-6">
        <div>
          <button
            onClick={() => router.push(`/${locale}/prescriptions`)}
            className="inline-flex items-center gap-1 text-xs font-semibold text-teal-700 hover:text-teal-900 mb-1"
          >
            <ArrowLeft className="w-3.5 h-3.5" /> Back to My Prescriptions
          </button>
          <h1 className="text-2xl font-bold text-slate-900">Order Prescribed Medicines</h1>
          <p className="text-xs text-slate-600 mt-0.5">
            Linkage 2 to 5: Verified clinician prescription routed directly to pharmacy and delivery partner.
          </p>
        </div>

        {error && (
          <div className="p-4 bg-rose-50 border border-rose-200 text-rose-800 rounded-xl text-sm flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {validation && validation.is_valid && (
          <form onSubmit={handlePlaceOrder} className="space-y-6">
            <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4 shadow-sm">
              <div className="flex items-center justify-between border-b border-slate-200 pb-3">
                <div className="flex items-center gap-2">
                  <FileText className="w-5 h-5 text-teal-700" />
                  <h2 className="text-base font-bold text-slate-900">Verified Prescription Items</h2>
                </div>
                {validation.practitioner_name && (
                  <span className="inline-flex items-center gap-1 text-xs font-semibold text-teal-800 bg-teal-50 px-2.5 py-1 rounded-full border border-teal-200">
                    <Stethoscope className="w-3.5 h-3.5" /> {validation.practitioner_name}
                  </span>
                )}
              </div>

              <div className="space-y-2.5">
                {validation.items.map((item, idx) => (
                  <div
                    key={idx}
                    className="flex justify-between items-center p-3.5 bg-slate-50 border border-slate-200 rounded-xl text-sm"
                  >
                    <div>
                      <p className="font-semibold text-slate-900">{item.medication_name}</p>
                      <p className="text-xs text-slate-500">{item.dosage}</p>
                    </div>
                    <span className="font-mono text-xs font-bold text-slate-700">
                      Qty: {item.quantity}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-3 shadow-sm">
              <h2 className="text-base font-bold text-slate-900 border-b border-slate-200 pb-3 flex items-center gap-2">
                <MapPin className="w-4 h-4 text-teal-700" /> Delivery Address
              </h2>
              <textarea
                required
                rows={3}
                value={deliveryAddress}
                onChange={(e) => setDeliveryAddress(e.target.value)}
                placeholder="House / Flat No., Street, Landmark, City, PIN Code"
                className="w-full p-3.5 bg-white border border-slate-300 rounded-xl text-sm text-slate-900 focus:border-teal-600 focus:outline-none"
              />
            </div>

            <button
              type="submit"
              disabled={placing || !deliveryAddress.trim()}
              className="w-full py-3.5 bg-teal-700 hover:bg-teal-800 text-white rounded-xl text-sm font-bold shadow-sm disabled:opacity-50"
            >
              {placing ? 'Dispatching Order...' : 'Place Prescription Delivery Order'}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
