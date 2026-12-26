'use client';

import React, { useEffect, useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import Link from 'next/link';
import { ArrowRight, Package, Pill } from 'lucide-react';
import { listOrders, cancelOrder, OrderOut } from '@/lib/api/pharmacy';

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

export default function PharmacyOrdersPage() {
  const router = useRouter();
  const params = useParams();
  const locale = (params?.locale as string) || 'en';

  const [orders, setOrders] = useState<OrderOut[]>([]);
  const [loading, setLoading] = useState(true);
  const [cancelling, setCancelling] = useState<string | null>(null);

  const fetchOrders = async () => {
    try {
      const data = await listOrders();
      setOrders(data);
    } catch {
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void fetchOrders();
  }, []);

  const handleCancel = async (orderId: string) => {
    if (!confirm('Cancel this medicine order?')) return;
    setCancelling(orderId);
    try {
      const updated = await cancelOrder(orderId);
      setOrders((prev) => prev.map((o) => (o.id === updated.id ? updated : o)));
    } catch (e: any) {
      alert(e.response?.data?.detail || 'Failed to cancel order');
    } finally {
      setCancelling(null);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 pb-24">
      <div className="max-w-4xl mx-auto p-6 md:p-10 space-y-6">
        <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-wrap justify-between items-center gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">My Medicine Orders</h1>
            <p className="text-xs text-slate-600 mt-0.5">
              Track prescription and non-prescription deliveries in real time.
            </p>
          </div>
          <Link
            href={`/${locale}/pharmacy`}
            className="inline-flex items-center gap-1.5 px-4 py-2 bg-teal-700 hover:bg-teal-800 text-white rounded-xl text-xs font-semibold"
          >
            <Pill className="w-4 h-4" /> Browse Medicines
          </Link>
        </div>

        {loading ? (
          <div className="space-y-3">
            {[1, 2].map((i) => (
              <div key={i} className="h-36 bg-white border border-slate-200 rounded-2xl animate-pulse" />
            ))}
          </div>
        ) : orders.length === 0 ? (
          <div className="bg-white border border-slate-200 rounded-2xl p-12 text-center space-y-3">
            <Package className="w-10 h-10 text-slate-300 mx-auto" />
            <p className="text-sm font-semibold text-slate-800">No medicine orders yet</p>
            <Link
              href={`/${locale}/pharmacy`}
              className="inline-flex items-center gap-1.5 px-4 py-2 bg-teal-700 text-white rounded-xl text-xs font-semibold"
            >
              Order from Indian Medicine Catalog
            </Link>
          </div>
        ) : (
          <div className="space-y-4">
            {orders.map((order) => (
              <div
                key={order.id}
                className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm space-y-3"
              >
                <div className="flex flex-wrap justify-between items-start gap-2 border-b border-slate-100 pb-3">
                  <div>
                    <span className="font-mono text-xs text-slate-500">
                      #{String(order.id).substring(0, 10).toUpperCase()}
                    </span>
                    <div className="text-xs text-slate-500 mt-0.5">
                      {new Date(order.created_at).toLocaleString()}
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-slate-100 text-slate-700 border border-slate-200">
                      {order.is_prescription_order ? 'Rx Order' : 'OTC Order'}
                    </span>
                    <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-teal-50 text-teal-800 border border-teal-200 capitalize">
                      {order.status.replace(/_/g, ' ')}
                    </span>
                  </div>
                </div>

                <div className="text-sm text-slate-800 space-y-1">
                  {order.items.map((item) => (
                    <div key={item.id} className="flex justify-between">
                      <span className="font-medium">
                        {item.medication_name} <span className="text-slate-500">({item.dosage})</span>
                      </span>
                      <span className="font-mono text-xs text-slate-600">x{item.quantity}</span>
                    </div>
                  ))}
                </div>

                <div className="flex flex-wrap justify-between items-center gap-2 pt-2 border-t border-slate-100">
                  <span className="text-xs text-slate-500 truncate max-w-sm">
                    To: {order.delivery_address}
                  </span>
                  <div className="flex gap-2">
                    {CANCELLABLE.has(order.status) && (
                      <button
                        onClick={() => handleCancel(order.id)}
                        disabled={cancelling === order.id}
                        className="px-3 py-1.5 bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 rounded-lg text-xs font-semibold"
                      >
                        Cancel
                      </button>
                    )}
                    <button
                      onClick={() => router.push(`/${locale}/pharmacy/order/${order.id}`)}
                      className="inline-flex items-center gap-1 px-3.5 py-1.5 bg-teal-700 hover:bg-teal-800 text-white rounded-lg text-xs font-semibold"
                    >
                      Track Order <ArrowRight className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
