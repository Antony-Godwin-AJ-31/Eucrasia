'use client';

import { useEffect, useState, useCallback } from 'react';
import { useRouter, usePathname } from 'next/navigation';
import dynamic from 'next/dynamic';
import {
  MapPin,
  Navigation,
  Clock,
  CheckCircle,
  XCircle,
  RefreshCw,
  LogOut,
  Truck,
  PackageCheck,
  AlertCircle,
  Inbox,
  History,
  IndianRupee,
} from 'lucide-react';
import {
  getMyPartnerProfile,
  getDeliveryAssignments,
  getAvailableOrders,
  getPartnerHistory,
  claimAvailableOrder,
  updatePartnerStatus,
  handleAssignment,
  createSampleOrder,
  DeliveryAssignment,
  DeliveryPartnerOut,
  PartnerHistoryResponse,
} from '@/lib/api/deliveryPartners';

const IS_DEV = process.env.NEXT_PUBLIC_APP_ENV === 'development';

const Map = dynamic(() => import('@/components/Map'), {
  ssr: false,
  loading: () => (
    <div className="h-56 w-full bg-[#F2EFE9] animate-pulse rounded-xl flex items-center justify-center text-slate-500 text-xs">
      Loading dispatch map...
    </div>
  ),
});

const ACTIVE_DELIVERY_STATES = new Set([
  'partner_en_route_to_pharmacy',
  'arrived_at_pharmacy',
  'pickup_verification',
  'medicine_collected',
  'partner_en_route_to_patient',
  'arrived_at_patient',
  'delivery_verification',
]);

export default function DeliveryPartnerDashboard() {
  const router = useRouter();
  const pathname = usePathname();
  const locale = pathname ? pathname.split('/')[1] || 'en' : 'en';

  const [partner, setPartner] = useState<DeliveryPartnerOut | null>(null);
  const [partnerId, setPartnerId] = useState<string | null>(null);
  const [isOnline, setIsOnline] = useState(false);
  const [tab, setTab] = useState<'queue' | 'pool' | 'history'>('queue');
  const [assignments, setAssignments] = useState<DeliveryAssignment[]>([]);
  const [availableOrders, setAvailableOrders] = useState<DeliveryAssignment[]>([]);
  const [historyData, setHistoryData] = useState<PartnerHistoryResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [coords, setCoords] = useState<{ lat: number; lng: number }>({
    lat: 13.0827,
    lng: 80.2707,
  });

  const refreshAll = useCallback(async (id: string) => {
    try {
      setError('');
      const [queue, pool, hist] = await Promise.all([
        getDeliveryAssignments(id),
        getAvailableOrders(id).catch(() => []),
        getPartnerHistory(id).catch(() => null),
      ]);
      setAssignments(queue);
      setAvailableOrders(pool);
      if (hist) setHistoryData(hist);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to sync delivery partner dispatch board.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const hydrate = async () => {
      try {
        const profile = await getMyPartnerProfile();
        setPartner(profile);
        setPartnerId(profile.id);
        localStorage.setItem('dp_id', profile.id);
        setIsOnline(String(profile.status).toLowerCase() === 'active');
        if (profile.current_lat && profile.current_lng) {
          setCoords({ lat: profile.current_lat, lng: profile.current_lng });
        }
        await refreshAll(profile.id);
      } catch {
        localStorage.removeItem('dp_id');
        localStorage.removeItem('partner_access_token');
        router.push(`/${locale}/delivery-partner`);
      }
    };
    void hydrate();
  }, [router, locale, refreshAll]);

  useEffect(() => {
    if (!partnerId || !isOnline) return;
    const interval = setInterval(() => {
      if (document.visibilityState === 'visible') void refreshAll(partnerId);
    }, 10000);
    return () => clearInterval(interval);
  }, [partnerId, isOnline, refreshAll]);

  useEffect(() => {
    if (typeof window !== 'undefined' && navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (pos) => setCoords({ lat: pos.coords.latitude, lng: pos.coords.longitude }),
        () => {},
        { timeout: 6000 }
      );
    }
  }, []);

  const toggleOnlineStatus = async () => {
    if (!partnerId) return;
    const newStatus = isOnline ? 'offline' : 'active';
    try {
      setError('');
      const updated = await updatePartnerStatus(partnerId, newStatus, coords.lat, coords.lng);
      setPartner(updated);
      const nowOnline = String(updated.status).toLowerCase() === 'active';
      setIsOnline(nowOnline);
      await refreshAll(partnerId);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Could not update online availability.');
    }
  };

  const onHandleAssignment = async (orderId: string, action: 'accept' | 'reject') => {
    if (!partnerId) return;
    try {
      setError('');
      await handleAssignment(partnerId, orderId, action);
      if (action === 'accept') {
        router.push(`/${locale}/delivery-partner/active/${orderId}`);
      } else {
        await refreshAll(partnerId);
      }
    } catch (err: any) {
      setError(err?.response?.data?.detail || `Failed to ${action} assignment.`);
    }
  };

  const onClaimOrder = async (orderId: string) => {
    if (!partnerId) return;
    try {
      setError('');
      await claimAvailableOrder(partnerId, orderId);
      router.push(`/${locale}/delivery-partner/active/${orderId}`);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Order is no longer available to claim.');
      await refreshAll(partnerId);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('dp_id');
    localStorage.removeItem('partner_access_token');
    router.push(`/${locale}/delivery-partner`);
  };

  if (!partnerId) return null;

  const pharmacyLocation =
    assignments.length > 0 ? { lat: coords.lat + 0.004, lng: coords.lng + 0.004 } : undefined;

  return (
    <div className="min-h-screen bg-[#FAF8F5] text-slate-900 pb-24">
      <header className="bg-white border-b border-[#E5E0D5] px-6 py-4 sticky top-0 z-10">
        <div className="max-w-4xl mx-auto flex flex-wrap justify-between items-center gap-4">
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-[#0F4C3A]/10 text-[#0F4C3A] rounded-xl border border-[#0F4C3A]/20">
              <Truck className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-slate-900">
                {partner?.full_name || 'Delivery Partner'}
              </h1>
              <p className="text-xs text-slate-500 font-mono">
                ID: {partnerId.substring(0, 8)} | Workload: {partner?.current_workload ?? 0}/
                {partner?.max_concurrent_deliveries ?? 3}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={toggleOnlineStatus}
              className={`inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full text-xs font-semibold border transition-colors ${
                isOnline
                  ? 'bg-emerald-50 text-emerald-900 border-emerald-300'
                  : 'bg-[#F2EFE9] text-slate-700 border-[#D4CEC1]'
              }`}
            >
              <span
                className={`w-2 h-2 rounded-full ${isOnline ? 'bg-emerald-600' : 'bg-slate-400'}`}
              />
              {isOnline ? 'Online (Receiving)' : 'Offline'}
            </button>
            <button
              onClick={handleLogout}
              className="p-2 bg-white border border-[#D4CEC1] hover:bg-[#FAF8F5] text-slate-700 rounded-xl"
              title="Sign out"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-4xl mx-auto p-6 space-y-6">
        {error && (
          <div className="p-3.5 bg-rose-50 border border-rose-200 rounded-xl text-xs text-rose-800 flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {/* KPI Strip */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="bg-white border border-[#E5E0D5] rounded-xl p-4">
            <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
              My Queue
            </p>
            <p className="text-2xl font-bold text-slate-900 mt-1">{assignments.length}</p>
          </div>
          <div className="bg-white border border-[#E5E0D5] rounded-xl p-4">
            <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Open Pool
            </p>
            <p className="text-2xl font-bold text-[#0F4C3A] mt-1">{availableOrders.length}</p>
          </div>
          <div className="bg-white border border-[#E5E0D5] rounded-xl p-4">
            <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Completed
            </p>
            <p className="text-2xl font-bold text-emerald-700 mt-1">
              {historyData?.completed_count ?? 0}
            </p>
          </div>
          <div className="bg-white border border-[#E5E0D5] rounded-xl p-4">
            <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Est. Earnings
            </p>
            <p className="text-2xl font-bold text-slate-900 mt-1 inline-flex items-center gap-0.5">
              <IndianRupee className="w-4 h-4 text-[#0F4C3A]" />
              {(historyData?.estimated_earnings_inr ?? 0).toFixed(0)}
            </p>
          </div>
        </div>

        {!isOnline ? (
          <div className="bg-white border border-[#E5E0D5] rounded-2xl p-12 text-center space-y-3 shadow-xs">
            <Clock className="w-12 h-12 text-slate-300 mx-auto" />
            <p className="text-base font-bold text-slate-900">You are currently offline</p>
            <p className="text-xs text-slate-600 max-w-sm mx-auto">
              Switch your status to Online above to receive OTC and prescription medicine deliveries from nearby pharmacies and claim unassigned orders.
            </p>
            <button
              onClick={toggleOnlineStatus}
              className="px-5 py-2.5 bg-[#0F4C3A] hover:bg-[#0B3B2D] text-white rounded-xl text-xs font-semibold"
            >
              Go Online Now
            </button>
          </div>
        ) : (
          <div className="space-y-6">
            <div className="bg-white border border-[#E5E0D5] p-3 rounded-2xl shadow-xs">
              <Map partnerLocation={coords} pharmacyLocation={pharmacyLocation} />
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="bg-[#F2EFE9] p-1 rounded-xl border border-[#E5E0D5] inline-flex gap-1">
                <button
                  type="button"
                  onClick={() => setTab('queue')}
                  className={`px-3.5 py-2 rounded-lg text-xs font-semibold inline-flex items-center gap-1.5 ${
                    tab === 'queue' ? 'bg-white text-[#0F4C3A] shadow-xs' : 'text-slate-600'
                  }`}
                >
                  <Inbox className="w-3.5 h-3.5" /> My Queue ({assignments.length})
                </button>
                <button
                  type="button"
                  onClick={() => setTab('pool')}
                  className={`px-3.5 py-2 rounded-lg text-xs font-semibold inline-flex items-center gap-1.5 ${
                    tab === 'pool' ? 'bg-white text-[#0F4C3A] shadow-xs' : 'text-slate-600'
                  }`}
                >
                  <PackageCheck className="w-3.5 h-3.5" /> Available Pool ({availableOrders.length})
                </button>
                <button
                  type="button"
                  onClick={() => setTab('history')}
                  className={`px-3.5 py-2 rounded-lg text-xs font-semibold inline-flex items-center gap-1.5 ${
                    tab === 'history' ? 'bg-white text-[#0F4C3A] shadow-xs' : 'text-slate-600'
                  }`}
                >
                  <History className="w-3.5 h-3.5" /> History ({historyData?.completed_count ?? 0})
                </button>
              </div>

              <button
                onClick={() => refreshAll(partnerId)}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-white border border-[#D4CEC1] rounded-lg text-xs font-semibold text-[#0F4C3A] hover:bg-[#FAF8F5]"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} /> Refresh
              </button>
            </div>

            {tab === 'queue' && (
              loading ? (
                <div className="bg-white border border-[#E5E0D5] rounded-2xl p-8 text-center text-sm text-slate-500">
                  Loading dispatch queue...
                </div>
              ) : assignments.length === 0 ? (
                <div className="bg-white border border-[#E5E0D5] rounded-2xl p-10 text-center space-y-4 shadow-xs">
                  <Navigation className="w-10 h-10 text-slate-300 mx-auto" />
                  <div>
                    <p className="text-slate-900 font-bold text-sm">
                      No assigned deliveries right now
                    </p>
                    <p className="text-xs text-slate-500 mt-1">
                      Incoming OTC and prescription orders auto-assign here, or check the Available Pool tab to claim waiting dispatches.
                    </p>
                  </div>
                  {IS_DEV && (
                    <button
                      type="button"
                      onClick={async () => {
                        setLoading(true);
                        try {
                          await createSampleOrder(partnerId);
                          await refreshAll(partnerId);
                        } finally {
                          setLoading(false);
                        }
                      }}
                      className="px-4 py-2 bg-[#F2EFE9] hover:bg-slate-200 border border-[#D4CEC1] text-slate-800 font-semibold text-xs rounded-xl"
                    >
                      Create Dev Test Dispatch
                    </button>
                  )}
                </div>
              ) : (
                <div className="space-y-4">
                  {assignments.map((assignment) => {
                    const isActive = ACTIVE_DELIVERY_STATES.has(assignment.status);
                    return (
                      <div
                        key={assignment.order_id}
                        className="bg-white border border-[#E5E0D5] rounded-2xl shadow-xs overflow-hidden"
                      >
                        {isActive ? (
                          <div className="p-5 bg-emerald-50/70 space-y-3">
                            <div className="flex justify-between items-center">
                              <span className="text-xs font-bold text-[#0F4C3A] uppercase">
                                Active Delivery: {assignment.status.replace(/_/g, ' ')}
                              </span>
                              <span className="font-mono text-xs text-slate-600">
                                #{assignment.order_id.substring(0, 8).toUpperCase()}
                              </span>
                            </div>
                            <p className="text-xs text-slate-700">
                              Pickup: {assignment.pharmacy_name} | Dropoff: {assignment.delivery_address}
                            </p>
                            <button
                              onClick={() =>
                                router.push(`/${locale}/delivery-partner/active/${assignment.order_id}`)
                              }
                              className="w-full py-2.5 bg-[#0F4C3A] hover:bg-[#0B3B2D] text-white font-semibold rounded-xl text-xs inline-flex items-center justify-center gap-2"
                            >
                              <Navigation className="w-4 h-4" /> Continue Delivery Workflow
                            </button>
                          </div>
                        ) : (
                          <div className="p-5 space-y-4">
                            <div className="flex justify-between items-start">
                              <span className="bg-[#FAF8F5] border border-[#E5E0D5] text-slate-800 text-xs font-mono font-semibold px-2.5 py-1 rounded-lg">
                                Order #{assignment.order_id.substring(0, 8).toUpperCase()}
                              </span>
                              <span className="text-xs font-semibold text-[#0F4C3A] bg-[#0F4C3A]/10 border border-[#0F4C3A]/20 px-2.5 py-1 rounded-full">
                                {assignment.items_count} item(s)
                              </span>
                            </div>

                            <div className="space-y-2.5 text-sm">
                              <div className="flex gap-2.5">
                                <MapPin className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
                                <div>
                                  <p className="text-xs text-slate-500 font-semibold">
                                    Pickup ({assignment.pharmacy_name || 'Assigned Pharmacy'})
                                  </p>
                                  <p className="text-slate-900 text-xs">
                                    {assignment.pharmacy_address || 'Address provided on acceptance'}
                                  </p>
                                </div>
                              </div>
                              <div className="flex gap-2.5">
                                <Navigation className="w-4 h-4 text-[#0F4C3A] shrink-0 mt-0.5" />
                                <div>
                                  <p className="text-xs text-slate-500 font-semibold">Patient Dropoff</p>
                                  <p className="text-slate-900 text-xs">{assignment.delivery_address}</p>
                                </div>
                              </div>
                            </div>

                            <div className="flex gap-3 pt-2 border-t border-[#F2EFE9]">
                              <button
                                onClick={() => onHandleAssignment(assignment.order_id, 'reject')}
                                className="flex-1 py-2.5 bg-white border border-[#D4CEC1] hover:bg-[#FAF8F5] text-slate-700 font-semibold rounded-xl text-xs inline-flex items-center justify-center gap-1.5"
                              >
                                <XCircle className="w-4 h-4" /> Decline
                              </button>
                              <button
                                onClick={() => onHandleAssignment(assignment.order_id, 'accept')}
                                className="flex-1 py-2.5 bg-[#0F4C3A] hover:bg-[#0B3B2D] text-white font-semibold rounded-xl text-xs inline-flex items-center justify-center gap-1.5"
                              >
                                <CheckCircle className="w-4 h-4" /> Accept Delivery
                              </button>
                            </div>
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              )
            )}

            {tab === 'pool' && (
              availableOrders.length === 0 ? (
                <div className="bg-white border border-[#E5E0D5] rounded-2xl p-10 text-center text-sm text-slate-500">
                  No unassigned waiting orders in the dispatch pool right now.
                </div>
              ) : (
                <div className="space-y-3">
                  {availableOrders.map((order) => (
                    <div
                      key={order.order_id}
                      className="bg-white border border-[#E5E0D5] rounded-2xl p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-xs"
                    >
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-xs font-bold text-slate-800">
                            Order #{order.order_id.substring(0, 8).toUpperCase()}
                          </span>
                          <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-amber-50 text-amber-900 border border-amber-200">
                            {order.items_count} item(s)
                          </span>
                        </div>
                        <p className="text-xs text-slate-700 font-semibold">
                          Pickup: {order.pharmacy_name || 'Local Pharmacy'}
                        </p>
                        <p className="text-xs text-slate-500">Dropoff: {order.delivery_address}</p>
                      </div>
                      <button
                        type="button"
                        onClick={() => onClaimOrder(order.order_id)}
                        className="px-4 py-2.5 bg-[#0F4C3A] hover:bg-[#0B3B2D] text-white text-xs font-semibold rounded-xl shrink-0"
                      >
                        Claim &amp; Start Pickup
                      </button>
                    </div>
                  ))}
                </div>
              )
            )}

            {tab === 'history' && (
              !historyData || historyData.orders.length === 0 ? (
                <div className="bg-white border border-[#E5E0D5] rounded-2xl p-10 text-center text-sm text-slate-500">
                  Completed medicine deliveries will appear here once OTP dropoff is verified.
                </div>
              ) : (
                <div className="space-y-3">
                  {historyData.orders.map((item) => (
                    <div
                      key={item.order_id}
                      className="bg-white border border-[#E5E0D5] rounded-xl p-4 flex justify-between items-center gap-4"
                    >
                      <div>
                        <p className="text-sm font-bold text-slate-900">
                          {item.pharmacy_name || 'Pharmacy'} {'->'} {item.delivery_address}
                        </p>
                        <p className="text-xs text-slate-500 font-mono mt-0.5">
                          #{item.order_id.substring(0, 8).toUpperCase()} | {item.items_count} item(s)
                        </p>
                      </div>
                      <span
                        className={`px-2.5 py-1 rounded-full text-xs font-semibold border capitalize ${
                          item.status === 'delivered'
                            ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                            : 'bg-slate-100 text-slate-600 border-slate-200'
                        }`}
                      >
                        {item.status}
                      </span>
                    </div>
                  ))}
                </div>
              )
            )}
          </div>
        )}
      </main>
    </div>
  );
}
