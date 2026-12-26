'use client';

import { useEffect, useState, useCallback } from 'react';
import { useRouter, useParams } from 'next/navigation';
import dynamic from 'next/dynamic';
import {
  MapPin,
  Navigation,
  Phone,
  CheckCircle,
  Package,
  Truck,
  KeyRound,
  ArrowLeft,
  AlertCircle,
  BellRing,
  Clock,
  RefreshCw,
} from 'lucide-react';
import {
  getPartnerOrder,
  getMyPartnerProfile,
  updateOrderStatus,
  verifyPickupOTP,
  verifyDeliveryOTP,
  updatePartnerLocation,
  requestPickupOTP,
  notifyPatientArrival,
  PartnerOrderDetail,
} from '@/lib/api/deliveryPartners';

const Map = dynamic(() => import('@/components/Map'), {
  ssr: false,
  loading: () => (
    <div className="h-56 w-full bg-[#F2EFE9] animate-pulse rounded-xl flex items-center justify-center text-slate-500 text-xs">
      Loading delivery route map...
    </div>
  ),
});

const STEPS = [
  { key: 'partner_en_route_to_pharmacy', label: 'To Pharmacy' },
  { key: 'arrived_at_pharmacy', label: 'At Pharmacy' },
  { key: 'pickup_verification', label: 'Pickup OTP' },
  { key: 'medicine_collected', label: 'Collected' },
  { key: 'partner_en_route_to_patient', label: 'Out for Delivery' },
  { key: 'arrived_at_patient', label: 'At Doorstep' },
  { key: 'delivery_verification', label: 'Delivery OTP' },
];

export default function ActiveDeliveryView() {
  const router = useRouter();
  const params = useParams();
  const locale = (params?.locale as string) || 'en';
  const orderId = (params?.orderId as string) || '';

  const [partnerId, setPartnerId] = useState<string>('');
  const [order, setOrder] = useState<PartnerOrderDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [otp, setOtp] = useState('');
  const [pickupOtpHint, setPickupOtpHint] = useState<string | null>(null);
  const [infoNotice, setInfoNotice] = useState<string>('');
  const [error, setError] = useState('');
  const [coords, setCoords] = useState<{ lat: number; lng: number }>({
    lat: 13.0827,
    lng: 80.2707,
  });

  const fetchOrder = useCallback(
    async (dpId?: string) => {
      try {
        let activeDpId = dpId || partnerId || localStorage.getItem('dp_id') || '';
        if (!activeDpId) {
          const me = await getMyPartnerProfile();
          activeDpId = me.id;
          localStorage.setItem('dp_id', me.id);
        }
        setPartnerId(activeDpId);
        const data = await getPartnerOrder(activeDpId, orderId);
        setOrder(data);
        if (data.dev_pickup_otp_hint) {
          setPickupOtpHint(data.dev_pickup_otp_hint);
        }
      } catch (err: any) {
        setError(err?.response?.data?.detail || 'Failed to load assigned delivery.');
      } finally {
        setLoading(false);
      }
    },
    [orderId, partnerId]
  );

  useEffect(() => {
    void fetchOrder();
    const interval = setInterval(() => {
      if (document.visibilityState === 'visible') void fetchOrder();
    }, 10000);
    return () => clearInterval(interval);
  }, [fetchOrder]);

  useEffect(() => {
    if (!partnerId || !orderId || typeof window === 'undefined' || !navigator.geolocation) return;
    const watchId = navigator.geolocation.watchPosition(
      (pos) => {
        const next = { lat: pos.coords.latitude, lng: pos.coords.longitude };
        setCoords(next);
        void updatePartnerLocation(partnerId, next.lat, next.lng, orderId).catch(() => {});
      },
      () => {},
      { enableHighAccuracy: false, maximumAge: 15000, timeout: 10000 }
    );
    return () => navigator.geolocation.clearWatch(watchId);
  }, [partnerId, orderId]);

  const handleStatusUpdate = async (newStatus: string) => {
    try {
      setActionLoading(true);
      setError('');
      setInfoNotice('');
      await updateOrderStatus(orderId, newStatus);
      await fetchOrder();
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to update status');
    } finally {
      setActionLoading(false);
    }
  };

  const handleRequestPickupOtp = async () => {
    try {
      setActionLoading(true);
      setError('');
      const resp = await requestPickupOTP(orderId);
      setInfoNotice(resp.message);
      if (resp.pickup_otp_hint) {
        setPickupOtpHint(resp.pickup_otp_hint);
      }
      await fetchOrder();
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Could not refresh pickup OTP.');
    } finally {
      setActionLoading(false);
    }
  };

  const handleNotifyArrival = async () => {
    if (!partnerId) return;
    try {
      setActionLoading(true);
      setError('');
      await notifyPatientArrival(partnerId, orderId);
      setInfoNotice('Patient notified via live tracking to generate and share their 6-digit delivery OTP.');
      await fetchOrder();
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Could not notify patient.');
    } finally {
      setActionLoading(false);
    }
  };

  const handleVerifyOTP = async (type: 'pickup' | 'delivery') => {
    try {
      setActionLoading(true);
      setError('');
      setInfoNotice('');
      if (type === 'pickup') {
        await verifyPickupOTP(orderId, otp);
        setInfoNotice('Pharmacy pickup confirmed. Proceed to patient address.');
      } else {
        await verifyDeliveryOTP(orderId, otp);
      }
      setOtp('');
      await fetchOrder();
    } catch (err: any) {
      setError(err?.response?.data?.detail || `Failed to verify ${type} OTP`);
    } finally {
      setActionLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#FAF8F5] flex items-center justify-center p-6">
        <p className="text-slate-600 text-sm">Loading assigned delivery details...</p>
      </div>
    );
  }

  if (!order) {
    return (
      <div className="min-h-screen bg-[#FAF8F5] flex flex-col items-center justify-center p-6 space-y-4">
        <AlertCircle className="w-10 h-10 text-rose-600" />
        <p className="text-slate-900 font-semibold">{error || 'Assigned order not found.'}</p>
        <button
          onClick={() => router.push(`/${locale}/delivery-partner/dashboard`)}
          className="px-4 py-2 bg-white border border-[#D4CEC1] rounded-xl text-xs font-semibold text-slate-800"
        >
          Back to Dashboard
        </button>
      </div>
    );
  }

  const s = order.status;

  if (s === 'delivered') {
    return (
      <div className="min-h-screen bg-[#FAF8F5] flex flex-col items-center justify-center p-6 text-center space-y-5">
        <div className="w-20 h-20 bg-emerald-100 text-emerald-700 rounded-full flex items-center justify-center">
          <CheckCircle className="w-10 h-10" />
        </div>
        <h1 className="text-2xl font-bold text-slate-900">Delivery Complete</h1>
        <p className="text-sm text-slate-600 max-w-sm">
          Handover verified via patient OTP. Your active workload has been decremented and this delivery is logged in your completed history.
        </p>
        <button
          onClick={() => router.push(`/${locale}/delivery-partner/dashboard`)}
          className="px-6 py-3 bg-[#0F4C3A] hover:bg-[#0B3B2D] text-white font-semibold rounded-xl text-sm"
        >
          Return to Partner Dashboard
        </button>
      </div>
    );
  }

  const targetLocation =
    order.pharmacy_lat && order.pharmacy_lng
      ? { lat: order.pharmacy_lat, lng: order.pharmacy_lng }
      : { lat: coords.lat + 0.004, lng: coords.lng + 0.004 };

  const currentStepIdx = STEPS.findIndex((st) => st.key === s);
  const pickupMapsUrl =
    order.pharmacy_lat && order.pharmacy_lng
      ? `https://www.google.com/maps/dir/?api=1&destination=${order.pharmacy_lat},${order.pharmacy_lng}`
      : `https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(
          order.pharmacy_address || order.pharmacy_name || ''
        )}`;
  const patientMapsUrl = `https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(
    order.delivery_address
  )}`;

  return (
    <div className="min-h-screen bg-[#FAF8F5] text-slate-900 pb-44">
      <header className="bg-white border-b border-[#E5E0D5] px-6 py-4 sticky top-0 z-10">
        <div className="max-w-3xl mx-auto flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <button
              onClick={() => router.push(`/${locale}/delivery-partner/dashboard`)}
              className="p-1.5 rounded-lg text-slate-600 hover:bg-[#FAF8F5]"
            >
              <ArrowLeft className="w-5 h-5" />
            </button>
            <div>
              <h1 className="font-bold text-slate-900 text-base">Active Delivery Workflow</h1>
              <p className="text-xs text-slate-500 font-mono">
                Order #{order.id.substring(0, 10).toUpperCase()}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => fetchOrder()}
            className="p-2 rounded-lg border border-[#E5E0D5] text-slate-600 hover:bg-[#FAF8F5]"
            title="Refresh order state"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
      </header>

      <main className="max-w-3xl mx-auto p-6 space-y-5">
        {/* Progress Stepper */}
        <div className="bg-white border border-[#E5E0D5] rounded-2xl p-4 shadow-xs overflow-x-auto">
          <div className="flex items-center justify-between min-w-[540px] gap-1">
            {STEPS.map((step, idx) => {
              const passed = currentStepIdx > idx;
              const current = currentStepIdx === idx;
              return (
                <div key={step.key} className="flex-1 flex flex-col items-center text-center gap-1">
                  <div
                    className={`w-6 h-6 rounded-full text-[11px] font-bold flex items-center justify-center ${
                      passed
                        ? 'bg-emerald-600 text-white'
                        : current
                          ? 'bg-[#0F4C3A] text-white ring-4 ring-[#0F4C3A]/15'
                          : 'bg-[#F2EFE9] text-slate-500'
                    }`}
                  >
                    {passed ? 'OK' : idx + 1}
                  </div>
                  <span
                    className={`text-[10px] font-semibold ${
                      current ? 'text-[#0F4C3A]' : passed ? 'text-emerald-700' : 'text-slate-400'
                    }`}
                  >
                    {step.label}
                  </span>
                </div>
              );
            })}
          </div>
        </div>

        <div className="bg-white p-3 rounded-2xl border border-[#E5E0D5] shadow-xs">
          <Map partnerLocation={coords} pharmacyLocation={targetLocation} />
        </div>

        <div className="bg-[#0F4C3A] text-white p-5 rounded-2xl shadow-sm flex items-center gap-4">
          <div className="bg-[#0B3B2D] p-3 rounded-xl">
            {s.includes('pharmacy') || s === 'pickup_verification' ? (
              <Package className="w-6 h-6" />
            ) : (
              <Truck className="w-6 h-6" />
            )}
          </div>
          <div>
            <p className="text-xs text-emerald-100 font-semibold uppercase tracking-wider">
              Current Stage
            </p>
            <p className="font-bold text-lg capitalize">{s.replace(/_/g, ' ')}</p>
          </div>
        </div>

        <div className="bg-white rounded-2xl shadow-xs border border-[#E5E0D5] p-5 space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
            <div>
              <h3 className="text-xs font-bold text-slate-500 uppercase mb-1.5">Pickup Pharmacy</h3>
              <div className="flex gap-2.5 items-start">
                <MapPin className="w-4 h-4 text-slate-500 mt-0.5 shrink-0" />
                <div className="text-sm">
                  <p className="font-semibold text-slate-900">{order.pharmacy_name || 'Pharmacy'}</p>
                  <p className="text-xs text-slate-600">{order.pharmacy_address || 'Address on dispatch'}</p>
                </div>
              </div>
            </div>
            <div className="flex flex-wrap gap-2 shrink-0">
              {order.pharmacy_phone && (
                <a
                  href={`tel:${order.pharmacy_phone}`}
                  className="inline-flex items-center gap-1 px-3 py-1.5 bg-[#FAF8F5] border border-[#D4CEC1] rounded-lg text-xs font-semibold text-slate-800"
                >
                  <Phone className="w-3.5 h-3.5 text-[#0F4C3A]" /> Call
                </a>
              )}
              <a
                href={pickupMapsUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 px-3 py-1.5 bg-[#0F4C3A] text-white rounded-lg text-xs font-semibold"
              >
                <Navigation className="w-3.5 h-3.5" /> Navigate Pickup
              </a>
            </div>
          </div>

          <div className="h-px bg-[#F2EFE9]" />

          <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
            <div>
              <h3 className="text-xs font-bold text-slate-500 uppercase mb-1.5">
                Deliver To Patient
              </h3>
              <div className="flex gap-2.5 items-start">
                <Navigation className="w-4 h-4 text-[#0F4C3A] mt-0.5 shrink-0" />
                <p className="text-sm text-slate-900">{order.delivery_address}</p>
              </div>
            </div>
            <a
              href={patientMapsUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 px-3 py-1.5 bg-[#0F4C3A] text-white rounded-lg text-xs font-semibold shrink-0 self-start"
            >
              <Navigation className="w-3.5 h-3.5" /> Navigate Dropoff
            </a>
          </div>
        </div>

        <div className="bg-white rounded-2xl shadow-xs border border-[#E5E0D5] p-5 space-y-2">
          <div className="flex items-center justify-between border-b border-[#F2EFE9] pb-2">
            <h3 className="text-xs font-bold text-slate-500 uppercase">
              Package Contents ({order.is_prescription_order ? 'Rx Sealed' : 'OTC'})
            </h3>
            <span className="text-xs font-mono font-semibold text-[#0F4C3A]">
              {order.items_count} item(s)
            </span>
          </div>
          {(order.items || []).map((item) => (
            <div
              key={item.id}
              className="flex justify-between text-sm py-1.5 border-b border-[#F2EFE9] last:border-0"
            >
              <span className="font-medium text-slate-900">
                {item.quantity}x {item.medication_name}
              </span>
              <span className="text-xs text-slate-500">{item.dosage}</span>
            </div>
          ))}
        </div>

        {(order.events || []).length > 0 && (
          <div className="bg-white rounded-2xl shadow-xs border border-[#E5E0D5] p-5 space-y-2.5">
            <h3 className="text-xs font-bold text-slate-500 uppercase flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5" /> Delivery Event Log
            </h3>
            <div className="space-y-2">
              {order.events.map((ev, idx) => (
                <div key={idx} className="flex justify-between gap-3 text-xs">
                  <div>
                    <span className="font-semibold text-slate-900 capitalize">
                      {ev.event_type.replace(/_/g, ' ')}
                    </span>
                    {ev.description && <span className="text-slate-600 ml-2">{ev.description}</span>}
                  </div>
                  <span className="text-slate-400 shrink-0 font-mono">
                    {new Date(ev.occurred_at).toLocaleTimeString()}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </main>

      <div className="fixed bottom-0 left-0 right-0 bg-white border-t border-[#E5E0D5] p-4 z-20">
        <div className="max-w-3xl mx-auto space-y-2">
          {error && (
            <p className="text-rose-700 text-xs text-center bg-rose-50 border border-rose-200 p-2 rounded-lg">
              {error}
            </p>
          )}
          {infoNotice && (
            <p className="text-emerald-800 text-xs text-center bg-emerald-50 border border-emerald-200 p-2 rounded-lg">
              {infoNotice}
            </p>
          )}

          {s === 'partner_en_route_to_pharmacy' && (
            <button
              onClick={() => handleStatusUpdate('arrived_at_pharmacy')}
              disabled={actionLoading}
              className="w-full py-3.5 bg-[#0F4C3A] hover:bg-[#0B3B2D] text-white font-semibold rounded-xl text-sm inline-flex items-center justify-center gap-2"
            >
              <MapPin className="w-4 h-4" /> Mark Arrived at Pharmacy
            </button>
          )}

          {s === 'arrived_at_pharmacy' && (
            <button
              onClick={() => handleStatusUpdate('pickup_verification')}
              disabled={actionLoading}
              className="w-full py-3.5 bg-[#0F4C3A] hover:bg-[#0B3B2D] text-white font-semibold rounded-xl text-sm inline-flex items-center justify-center gap-2"
            >
              <KeyRound className="w-4 h-4" /> Request Pharmacy Pickup OTP
            </button>
          )}

          {s === 'pickup_verification' && (
            <div className="space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                <span className="text-slate-600 font-medium">
                  Enter the 6-digit pickup handover OTP from the pharmacist
                </span>
                <div className="flex items-center gap-2">
                  {pickupOtpHint && (
                    <span className="px-2 py-0.5 rounded bg-amber-50 border border-amber-200 font-mono font-bold text-amber-900">
                      Counter Code: {pickupOtpHint}
                    </span>
                  )}
                  <button
                    type="button"
                    onClick={handleRequestPickupOtp}
                    disabled={actionLoading}
                    className="text-xs font-semibold text-[#0F4C3A] hover:underline"
                  >
                    Refresh Pickup OTP
                  </button>
                </div>
              </div>
              <div className="flex gap-2">
                <input
                  type="text"
                  value={otp}
                  onChange={(e) => setOtp(e.target.value)}
                  placeholder="Enter 6-digit Pickup OTP"
                  maxLength={6}
                  className="flex-1 px-4 py-2.5 bg-[#FAF8F5] border border-[#D4CEC1] rounded-xl text-center text-lg font-mono font-bold tracking-widest focus:border-[#0F4C3A] outline-none"
                />
                <button
                  onClick={() => handleVerifyOTP('pickup')}
                  disabled={actionLoading || otp.length < 4}
                  className="px-5 bg-[#0F4C3A] hover:bg-[#0B3B2D] text-white font-semibold rounded-xl text-sm disabled:opacity-50"
                >
                  Verify Pickup
                </button>
              </div>
            </div>
          )}

          {s === 'medicine_collected' && (
            <button
              onClick={() => handleStatusUpdate('partner_en_route_to_patient')}
              disabled={actionLoading}
              className="w-full py-3.5 bg-[#0F4C3A] hover:bg-[#0B3B2D] text-white font-semibold rounded-xl text-sm inline-flex items-center justify-center gap-2"
            >
              <Truck className="w-4 h-4" /> Mark Out for Delivery to Patient
            </button>
          )}

          {s === 'partner_en_route_to_patient' && (
            <button
              onClick={() => handleStatusUpdate('arrived_at_patient')}
              disabled={actionLoading}
              className="w-full py-3.5 bg-[#0F4C3A] hover:bg-[#0B3B2D] text-white font-semibold rounded-xl text-sm inline-flex items-center justify-center gap-2"
            >
              <MapPin className="w-4 h-4" /> Mark Arrived at Patient Address
            </button>
          )}

          {s === 'arrived_at_patient' && (
            <div className="flex flex-col sm:flex-row gap-2">
              <button
                type="button"
                onClick={handleNotifyArrival}
                disabled={actionLoading}
                className="sm:w-1/2 py-3.5 bg-[#FAF8F5] border border-[#D4CEC1] hover:bg-[#F2EFE9] text-slate-900 font-semibold rounded-xl text-xs inline-flex items-center justify-center gap-2"
              >
                <BellRing className="w-4 h-4 text-[#0F4C3A]" /> Notify Patient for OTP
              </button>
              <button
                onClick={() => handleStatusUpdate('delivery_verification')}
                disabled={actionLoading}
                className="sm:w-1/2 py-3.5 bg-[#0F4C3A] hover:bg-[#0B3B2D] text-white font-semibold rounded-xl text-sm inline-flex items-center justify-center gap-2"
              >
                <KeyRound className="w-4 h-4" /> Verify Patient Delivery OTP
              </button>
            </div>
          )}

          {s === 'delivery_verification' && (
            <div className="space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                <span className="text-slate-600 font-medium">
                  Enter the 6-digit delivery OTP shown on the patient&apos;s order tracking page
                </span>
                <button
                  type="button"
                  onClick={handleNotifyArrival}
                  disabled={actionLoading}
                  className="inline-flex items-center gap-1 text-xs font-semibold text-[#0F4C3A] hover:underline"
                >
                  <BellRing className="w-3.5 h-3.5" /> Ping Patient for OTP
                </button>
              </div>
              <div className="flex gap-2">
                <input
                  type="text"
                  value={otp}
                  onChange={(e) => setOtp(e.target.value)}
                  placeholder="Enter 6-digit Delivery OTP"
                  maxLength={6}
                  className="flex-1 px-4 py-2.5 bg-[#FAF8F5] border border-[#D4CEC1] rounded-xl text-center text-lg font-mono font-bold tracking-widest focus:border-[#0F4C3A] outline-none"
                />
                <button
                  onClick={() => handleVerifyOTP('delivery')}
                  disabled={actionLoading || otp.length < 4}
                  className="px-5 bg-[#0F4C3A] hover:bg-[#0B3B2D] text-white font-semibold rounded-xl text-sm disabled:opacity-50"
                >
                  Complete Delivery
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
