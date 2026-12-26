'use client';

import React, { useEffect, useState, useCallback } from 'react';
import { useParams, useRouter } from 'next/navigation';
import {
  Phone,
  Shield,
  CheckCircle2,
  Clock,
  Truck,
  ArrowLeft,
  KeyRound,
  AlertCircle,
} from 'lucide-react';
import {
  getOrder,
  cancelOrder,
  generateDeliveryOTP,
  OrderOut,
  OTPResponse,
} from '@/lib/api/pharmacy';

const STATE_LABELS: Record<string, string> = {
  order_created: 'Order Created',
  pharmacy_searching: 'Finding Pharmacy',
  pharmacy_selected: 'Pharmacy Selected',
  awaiting_pharmacy_confirmation: 'Awaiting Pharmacy Confirmation',
  pharmacy_confirmed: 'Pharmacy Confirmed',
  delivery_partner_searching: 'Finding Delivery Partner',
  delivery_assigned: 'Delivery Partner Assigned',
  partner_en_route_to_pharmacy: 'Partner Heading to Pharmacy',
  arrived_at_pharmacy: 'Partner at Pharmacy',
  pickup_verification: 'Pickup Verification',
  medicine_collected: 'Medicines Collected',
  partner_en_route_to_patient: 'Out for Delivery to You',
  arrived_at_patient: 'Partner Arrived at Doorstep',
  delivery_verification: 'Delivery OTP Verification',
  delivered: 'Delivered',
  cancelled: 'Cancelled',
  failed: 'Failed',
};

const STATE_ORDER = [
  'order_created',
  'pharmacy_confirmed',
  'delivery_assigned',
  'partner_en_route_to_pharmacy',
  'arrived_at_pharmacy',
  'pickup_verification',
  'medicine_collected',
  'partner_en_route_to_patient',
  'arrived_at_patient',
  'delivery_verification',
  'delivered',
];

const CANCELLABLE = new Set([
  'order_created',
  'pharmacy_searching',
  'pharmacy_selected',
  'awaiting_pharmacy_confirmation',
  'pharmacy_confirmed',
  'delivery_partner_searching',
  'delivery_assigned',
  'partner_en_route_to_pharmacy',
  'arrived_at_pharmacy',
]);

export default function OrderTrackingPage() {
  const router = useRouter();
  const params = useParams();
  const locale = (params?.locale as string) || 'en';
  const orderId = params?.orderId as string;

  const [order, setOrder] = useState<OrderOut | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [cancelling, setCancelling] = useState(false);
  const [otpData, setOtpData] = useState<OTPResponse | null>(null);
  const [generatingOtp, setGeneratingOtp] = useState(false);
  const [arrivalNotice, setArrivalNotice] = useState<string | null>(null);
  const [livePartnerCoords, setLivePartnerCoords] = useState<{ lat: number; lng: number } | null>(null);

  const fetchOrder = useCallback(async () => {
    try {
      const data = await getOrder(orderId);
      setOrder(data);
    } catch (e: any) {
      setError(e.response?.data?.detail || 'Failed to load order');
    } finally {
      setLoading(false);
    }
  }, [orderId]);

  useEffect(() => {
    void fetchOrder();
    const interval = setInterval(() => void fetchOrder(), 10000);

    let ws: WebSocket | null = null;
    try {
      const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const wsHost = process.env.NEXT_PUBLIC_API_URL
        ? process.env.NEXT_PUBLIC_API_URL.replace(/^http/, 'ws')
        : `${wsProtocol}//${window.location.hostname}:8000`;
      ws = new WebSocket(`${wsHost}/api/v1/ws/delivery/${orderId}`);
      ws.onmessage = (evt) => {
        try {
          const msg = JSON.parse(evt.data);
          if (msg.lat != null && msg.lng != null) {
            setLivePartnerCoords({ lat: Number(msg.lat), lng: Number(msg.lng) });
          }
          if (msg.event === 'partner_arrived_otp_requested') {
            setArrivalNotice(
              `${msg.partner_name || 'Your delivery partner'} has arrived and is ready for your 6-digit Delivery OTP.`
            );
          }
        } catch {}
        void fetchOrder();
      };
    } catch {}

    return () => {
      clearInterval(interval);
      if (ws && ws.readyState === WebSocket.OPEN) ws.close();
    };
  }, [fetchOrder, orderId]);

  const handleCancel = async () => {
    if (!confirm('Cancel this medicine order?')) return;
    setCancelling(true);
    try {
      const updated = await cancelOrder(orderId);
      setOrder(updated);
    } catch (e: any) {
      alert(e.response?.data?.detail || 'Failed to cancel order');
    } finally {
      setCancelling(false);
    }
  };

  const handleGenerateOTP = async () => {
    setGeneratingOtp(true);
    try {
      const resp = await generateDeliveryOTP(orderId);
      setOtpData(resp);
    } catch (e: any) {
      alert(e.response?.data?.detail || 'Failed to generate OTP');
    } finally {
      setGeneratingOtp(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50 p-6 md:p-12">
        <div className="max-w-3xl mx-auto h-64 bg-white border border-slate-200 rounded-2xl animate-pulse" />
      </div>
    );
  }

  if (error || !order) {
    return (
      <div className="min-h-screen bg-slate-50 p-12 text-center space-y-4">
        <AlertCircle className="w-10 h-10 text-rose-600 mx-auto" />
        <p className="text-slate-900 font-semibold">{error || 'Order not found'}</p>
        <button
          onClick={() => router.push(`/${locale}/pharmacy/orders`)}
          className="px-4 py-2 bg-white border border-slate-300 rounded-xl text-xs font-semibold text-slate-800"
        >
          Back to Orders
        </button>
      </div>
    );
  }

  const currentIdx = STATE_ORDER.indexOf(order.status);
  const isTerminal =
    order.status === 'delivered' || order.status === 'cancelled' || order.status === 'failed';

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 pb-24">
      <div className="max-w-3xl mx-auto p-6 md:p-8 space-y-6">
        <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-wrap justify-between items-start gap-4">
          <div>
            <button
              onClick={() => router.push(`/${locale}/pharmacy/orders`)}
              className="inline-flex items-center gap-1 text-xs font-semibold text-teal-700 hover:text-teal-900 mb-1"
            >
              <ArrowLeft className="w-3.5 h-3.5" /> All Orders
            </button>
            <h1 className="text-2xl font-bold text-slate-900">Live Order Tracking</h1>
            <p className="text-xs text-slate-500 font-mono mt-0.5">
              Order #{String(order.id).substring(0, 12).toUpperCase()}
            </p>
          </div>
          <div className="flex gap-2">
            <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-slate-100 text-slate-700 border border-slate-200">
              {order.is_prescription_order ? 'Prescription Order' : 'OTC Order'}
            </span>
            <span
              className={`px-2.5 py-1 rounded-full text-xs font-semibold border ${
                order.status === 'delivered'
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                  : isTerminal
                    ? 'bg-rose-50 text-rose-700 border-rose-200'
                    : 'bg-teal-50 text-teal-800 border-teal-200'
              }`}
            >
              {STATE_LABELS[order.status] || order.status}
            </span>
          </div>
        </div>

        {/* Order Progress */}
        <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-3">
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
            Fulfillment Progress
          </h3>
          <div className="space-y-2">
            {STATE_ORDER.map((state, idx) => {
              const isPassed = currentIdx >= 0 && idx < currentIdx;
              const isCurrent = state === order.status;
              if (currentIdx >= 0 && idx > currentIdx + 2) return null;
              return (
                <div key={state} className="flex items-center gap-3 text-sm">
                  <div
                    className={`h-2.5 w-2.5 rounded-full shrink-0 ${
                      isPassed
                        ? 'bg-emerald-600'
                        : isCurrent
                          ? 'bg-teal-700 ring-4 ring-teal-100'
                          : 'bg-slate-200'
                    }`}
                  />
                  <span
                    className={
                      isPassed
                        ? 'text-emerald-700 font-medium'
                        : isCurrent
                          ? 'text-slate-900 font-bold'
                          : 'text-slate-400'
                    }
                  >
                    {STATE_LABELS[state] || state}
                  </span>
                </div>
              );
            })}
          </div>
        </div>

        {/* Delivery OTP Verification */}
        {!isTerminal && !order.delivery_verified_at && (
          <div className="bg-white border border-teal-200 rounded-2xl p-6 shadow-sm space-y-3">
            {arrivalNotice && (
              <div className="p-3 bg-amber-50 border border-amber-200 rounded-xl text-xs font-semibold text-amber-900">
                {arrivalNotice}
              </div>
            )}
            <div className="flex items-center gap-2">
              <KeyRound className="w-5 h-5 text-teal-700" />
              <h3 className="text-sm font-bold text-slate-900">Patient Delivery Handshake OTP</h3>
            </div>
            {otpData ? (
              <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-5 text-center space-y-1">
                <p className="text-xs font-bold text-emerald-800 uppercase">
                  Share OTP on Partner Arrival
                </p>
                <p className="text-4xl font-mono font-bold text-emerald-900 tracking-widest">
                  {otpData.otp}
                </p>
                <p className="text-xs text-emerald-700">
                  Valid for {otpData.expires_in_minutes} minutes
                </p>
              </div>
            ) : (
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <p className="text-xs text-slate-600">
                  Generate a 6-digit OTP to verify handover when your delivery partner reaches your address.
                </p>
                <button
                  onClick={handleGenerateOTP}
                  disabled={generatingOtp}
                  className="px-4 py-2 bg-teal-700 hover:bg-teal-800 text-white rounded-xl text-xs font-semibold shrink-0 disabled:opacity-50"
                >
                  {generatingOtp ? 'Generating...' : 'Generate Delivery OTP'}
                </button>
              </div>
            )}
          </div>
        )}

        {order.delivery_verified_at && (
          <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-6 text-center space-y-1">
            <CheckCircle2 className="w-10 h-10 text-emerald-700 mx-auto" />
            <p className="text-emerald-900 font-bold text-base">Delivery Verified</p>
            <p className="text-xs text-emerald-700">
              Completed at {new Date(order.delivery_verified_at).toLocaleString()}
            </p>
          </div>
        )}

        {/* Pharmacy & Partner Details */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {order.pharmacy_name && (
            <div className="bg-white border border-slate-200 rounded-2xl p-5 space-y-2 shadow-sm">
              <h3 className="text-xs font-bold uppercase text-slate-500">Pharmacy</h3>
              <p className="font-bold text-slate-900 text-sm">{order.pharmacy_name}</p>
              {order.pharmacy_address && <p className="text-xs text-slate-600">{order.pharmacy_address}</p>}
              {order.pharmacy_phone && (
                <a
                  href={`tel:${order.pharmacy_phone}`}
                  className="inline-flex items-center gap-1.5 text-xs font-semibold text-teal-700"
                >
                  <Phone className="w-3.5 h-3.5" /> {order.pharmacy_phone}
                </a>
              )}
            </div>
          )}

          {order.delivery_partner_name && (
            <div className="bg-white border border-slate-200 rounded-2xl p-5 space-y-2 shadow-sm">
              <h3 className="text-xs font-bold uppercase text-slate-500 flex items-center gap-1.5">
                <Truck className="w-3.5 h-3.5 text-teal-700" /> Delivery Partner
              </h3>
              <p className="font-bold text-slate-900 text-sm">{order.delivery_partner_name}</p>
              {livePartnerCoords && (
                <p className="text-[11px] font-mono text-emerald-700">
                  Live GPS: {livePartnerCoords.lat.toFixed(4)}, {livePartnerCoords.lng.toFixed(4)}
                </p>
              )}
              {order.delivery_partner_phone && (
                <a
                  href={`tel:${order.delivery_partner_phone}`}
                  className="inline-flex items-center gap-1.5 text-xs font-semibold text-teal-700"
                >
                  <Phone className="w-3.5 h-3.5" /> {order.delivery_partner_phone}
                </a>
              )}
              <p className="text-[11px] text-slate-500 flex items-center gap-1 pt-1">
                <Shield className="w-3 h-3 text-teal-700" /> Only delivery address and order items are shared with the partner.
              </p>
            </div>
          )}
        </div>

        {/* Medicines */}
        <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-3 shadow-sm">
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">Medicines</h3>
          {order.items.map((item) => (
            <div key={item.id} className="flex justify-between items-center text-sm py-1 border-b border-slate-100 last:border-0">
              <span className="font-semibold text-slate-900">
                {item.medication_name} <span className="text-slate-500 font-normal">| {item.dosage}</span>
              </span>
              <span className="font-mono text-xs font-bold text-teal-800">Qty {item.quantity}</span>
            </div>
          ))}
        </div>

        {/* Timeline */}
        {order.events.length > 0 && (
          <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-3 shadow-sm">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5" /> Event Timeline
            </h3>
            <div className="space-y-2">
              {order.events.map((event, idx) => (
                <div key={idx} className="flex justify-between items-start gap-3 text-xs">
                  <div>
                    <span className="font-semibold text-slate-900 capitalize">
                      {event.event_type.replace(/_/g, ' ')}
                    </span>
                    {event.description && <span className="text-slate-600 ml-2">{event.description}</span>}
                  </div>
                  <span className="text-slate-400 shrink-0">
                    {new Date(event.occurred_at).toLocaleTimeString()}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {CANCELLABLE.has(order.status) && (
          <div className="flex justify-end">
            <button
              onClick={handleCancel}
              disabled={cancelling}
              className="px-4 py-2 bg-rose-50 hover:bg-rose-100 border border-rose-200 text-rose-700 rounded-xl text-xs font-semibold"
            >
              {cancelling ? 'Cancelling...' : 'Cancel Order'}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
