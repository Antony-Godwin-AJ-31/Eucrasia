'use client';

import React, { useState, useEffect } from 'react';
import { useRouter, useParams, useSearchParams } from 'next/navigation';
import Link from 'next/link';
import {
  ShoppingBag,
  MapPin,
  CheckCircle2,
  ArrowLeft,
  ArrowRight,
  Plus,
  Minus,
  Trash2,
  AlertCircle,
} from 'lucide-react';
import { placeDirectOrder, searchNearbyPharmacies, PharmacyResult, OrderOut } from '@/lib/api/pharmacy';
import { useCartStore } from '@/stores/cartStore';

export default function DirectOrderPage() {
  const router = useRouter();
  const params = useParams();
  const searchParams = useSearchParams();
  const locale = (params?.locale as string) || 'en';

  const legacyMedicine = searchParams?.get('medicine') || '';
  const legacyDosage = searchParams?.get('dosage') || 'Standard';

  const cartItems = useCartStore((s) => s.items);
  const selectedPharmacy = useCartStore((s) => s.selectedPharmacy);
  const setSelectedPharmacy = useCartStore((s) => s.setSelectedPharmacy);
  const updateQuantity = useCartStore((s) => s.updateQuantity);
  const removeItem = useCartStore((s) => s.removeItem);
  const clearCart = useCartStore((s) => s.clearCart);

  const [deliveryAddress, setDeliveryAddress] = useState('');
  const [coords, setCoords] = useState<{ lat: number; lng: number } | null>(null);
  const [pharmacies, setPharmacies] = useState<PharmacyResult[]>([]);
  const [placing, setPlacing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [createdOrder, setCreatedOrder] = useState<OrderOut | null>(null);

  const [legacyQty, setLegacyQty] = useState(1);

  useEffect(() => {
    if (typeof window !== 'undefined' && navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          const lat = pos.coords.latitude;
          const lng = pos.coords.longitude;
          setCoords({ lat, lng });
          searchNearbyPharmacies(lat, lng, 15)
            .then((res) => setPharmacies(res))
            .catch(() => {});
        },
        () => {
          searchNearbyPharmacies(13.0827, 80.2707, 15)
            .then((res) => setPharmacies(res))
            .catch(() => {});
        },
        { timeout: 6000 }
      );
    }
  }, []);

  const hasCartItems = cartItems.length > 0;
  const hasItems = hasCartItems || Boolean(legacyMedicine);

  const handleSubmitOrder = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!deliveryAddress.trim() || !hasItems) return;

    setPlacing(true);
    setError(null);
    try {
      const itemsPayload = hasCartItems
        ? cartItems.map((i) => ({
            medicine_id: i.medicine_id,
            medication_name: i.brand_name,
            dosage: i.strength || i.dosage_form || 'Standard',
            quantity: i.quantity,
            unit_price: i.mrp_inr || undefined,
          }))
        : [
            {
              medication_name: legacyMedicine,
              dosage: legacyDosage,
              quantity: legacyQty,
            },
          ];

      const chosen = selectedPharmacy || pharmacies[0];
      const order = await placeDirectOrder({
        delivery_address: deliveryAddress.trim(),
        items: itemsPayload,
        pharmacy_id: chosen?.id,
        pharmacy_name: chosen?.name,
        pharmacy_address: chosen?.address,
        pharmacy_phone: chosen?.phone || undefined,
        patient_lat: coords?.lat,
        patient_lng: coords?.lng,
      });

      if (hasCartItems) {
        clearCart();
      }
      setCreatedOrder(order);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Could not place medicine order.');
    } finally {
      setPlacing(false);
    }
  };

  if (createdOrder) {
    return (
      <div className="min-h-screen bg-slate-50 py-12 px-4">
        <div className="max-w-xl mx-auto bg-white border border-emerald-200 rounded-2xl p-8 shadow-sm text-center space-y-5">
          <div className="w-14 h-14 rounded-full bg-emerald-50 text-emerald-700 mx-auto flex items-center justify-center">
            <CheckCircle2 className="w-8 h-8" />
          </div>
          <h1 className="text-2xl font-bold text-slate-900">Order Confirmed & Dispatched</h1>
          <p className="text-sm text-slate-600">
            Order #{createdOrder.id.substring(0, 8).toUpperCase()} is now linked to the Eucrasia Delivery Partner fleet.
          </p>
          {createdOrder.pharmacy_name && (
            <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 text-xs text-slate-700">
              Fulfilling Pharmacy: <span className="font-bold text-slate-900">{createdOrder.pharmacy_name}</span>
            </div>
          )}
          <div className="flex flex-wrap justify-center gap-3 pt-2">
            <button
              onClick={() => router.push(`/${locale}/pharmacy/order/${createdOrder.id}`)}
              className="px-5 py-2.5 bg-teal-700 hover:bg-teal-800 text-white rounded-xl text-sm font-semibold inline-flex items-center gap-2"
            >
              Track Live Delivery <ArrowRight className="w-4 h-4" />
            </button>
            <button
              onClick={() => router.push(`/${locale}/pharmacy`)}
              className="px-5 py-2.5 bg-white border border-slate-300 hover:bg-slate-50 text-slate-800 rounded-xl text-sm font-semibold"
            >
              Back to Catalog
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 pb-24">
      <div className="max-w-3xl mx-auto px-4 md:px-8 py-8 space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <Link
              href={`/${locale}/pharmacy`}
              className="inline-flex items-center gap-1 text-xs font-semibold text-teal-700 hover:text-teal-900 mb-1"
            >
              <ArrowLeft className="w-3.5 h-3.5" /> Back to Medicine Catalog
            </Link>
            <h1 className="text-2xl font-bold text-slate-900">Direct OTC Medicine Checkout</h1>
            <p className="text-xs text-slate-600 mt-0.5">
              Non-prescription medicines ordered here are automatically routed to the nearest pharmacy and an online Delivery Partner.
            </p>
          </div>
        </div>

        {error && (
          <div className="p-4 bg-rose-50 border border-rose-200 text-rose-800 rounded-xl text-sm flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {!hasItems ? (
          <div className="bg-white border border-slate-200 rounded-2xl p-8 text-center space-y-4">
            <ShoppingBag className="w-10 h-10 text-slate-300 mx-auto" />
            <p className="text-sm font-semibold text-slate-800">No medicines selected for checkout</p>
            <Link
              href={`/${locale}/pharmacy`}
              className="inline-flex items-center gap-2 px-4 py-2 bg-teal-700 text-white rounded-xl text-xs font-semibold"
            >
              Browse Indian Medicine Catalog
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmitOrder} className="space-y-6">
            {/* Items */}
            <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4 shadow-sm">
              <h2 className="text-base font-bold text-slate-900 border-b border-slate-200 pb-3">
                1. Selected OTC Medicines
              </h2>

              {hasCartItems ? (
                <div className="space-y-3">
                  {cartItems.map((item) => (
                    <div
                      key={item.medicine_id}
                      className="flex flex-wrap justify-between items-center gap-3 p-3.5 bg-slate-50 border border-slate-200 rounded-xl"
                    >
                      <div>
                        <p className="font-semibold text-sm text-slate-900">{item.brand_name}</p>
                        <p className="text-xs text-slate-500">
                          {item.generic_name} | {item.mrp_inr ? `Rs. ${item.mrp_inr.toFixed(2)}` : 'OTC'}
                        </p>
                      </div>
                      <div className="flex items-center gap-2">
                        <button
                          type="button"
                          onClick={() => updateQuantity(item.medicine_id, item.quantity - 1)}
                          className="w-7 h-7 bg-white border border-slate-300 rounded-lg flex items-center justify-center"
                        >
                          <Minus className="w-3.5 h-3.5" />
                        </button>
                        <span className="text-sm font-bold w-6 text-center">{item.quantity}</span>
                        <button
                          type="button"
                          onClick={() => updateQuantity(item.medicine_id, item.quantity + 1)}
                          className="w-7 h-7 bg-white border border-slate-300 rounded-lg flex items-center justify-center"
                        >
                          <Plus className="w-3.5 h-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => removeItem(item.medicine_id)}
                          className="p-1 text-rose-600 hover:text-rose-800 ml-1"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="flex justify-between items-center p-4 bg-slate-50 border border-slate-200 rounded-xl">
                  <div>
                    <p className="font-bold text-slate-900">{legacyMedicine}</p>
                    <p className="text-xs text-slate-500">{legacyDosage}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setLegacyQty(Math.max(1, legacyQty - 1))}
                      className="w-7 h-7 bg-white border border-slate-300 rounded-lg flex items-center justify-center"
                    >
                      <Minus className="w-3.5 h-3.5" />
                    </button>
                    <span className="text-sm font-bold w-6 text-center">{legacyQty}</span>
                    <button
                      type="button"
                      onClick={() => setLegacyQty(Math.min(10, legacyQty + 1))}
                      className="w-7 h-7 bg-white border border-slate-300 rounded-lg flex items-center justify-center"
                    >
                      <Plus className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              )}
            </div>

            {/* Pharmacy Selection */}
            <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-3 shadow-sm">
              <div className="flex justify-between items-center border-b border-slate-200 pb-3">
                <h2 className="text-base font-bold text-slate-900">2. Dispatch Pharmacy</h2>
                <Link
                  href={`/${locale}/pharmacy/nearby`}
                  className="text-xs font-semibold text-teal-700 hover:underline"
                >
                  Choose another nearby
                </Link>
              </div>
              {selectedPharmacy ? (
                <div className="p-3.5 bg-teal-50 border border-teal-200 rounded-xl text-xs">
                  <p className="font-bold text-slate-900">{selectedPharmacy.name}</p>
                  <p className="text-slate-600 mt-0.5">{selectedPharmacy.address}</p>
                </div>
              ) : pharmacies.length > 0 ? (
                <div className="space-y-2">
                  <select
                    value={pharmacies[0]?.id}
                    onChange={(e) => {
                      const found = pharmacies.find((p) => p.id === e.target.value);
                      if (found) {
                        setSelectedPharmacy({
                          id: found.id,
                          name: found.name,
                          address: found.address,
                          phone: found.phone,
                          lat: found.lat,
                          lng: found.lng,
                        });
                      }
                    }}
                    className="w-full px-3 py-2.5 bg-white border border-slate-300 rounded-xl text-sm text-slate-900"
                  >
                    {pharmacies.slice(0, 6).map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name} ({p.distance_km.toFixed(1)} km)
                      </option>
                    ))}
                  </select>
                </div>
              ) : (
                <p className="text-xs text-slate-500">
                  Nearest active pharmacy will be automatically assigned upon order placement.
                </p>
              )}
            </div>

            {/* Delivery Address */}
            <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-3 shadow-sm">
              <h2 className="text-base font-bold text-slate-900 border-b border-slate-200 pb-3 flex items-center gap-2">
                <MapPin className="w-4 h-4 text-teal-700" /> 3. Delivery Address
              </h2>
              <textarea
                required
                rows={3}
                value={deliveryAddress}
                onChange={(e) => setDeliveryAddress(e.target.value)}
                placeholder="Flat / House No., Street, Landmark, City, PIN Code"
                className="w-full p-3.5 bg-white border border-slate-300 rounded-xl text-sm text-slate-900 focus:border-teal-600 focus:outline-none"
              />
            </div>

            <button
              type="submit"
              disabled={placing || !deliveryAddress.trim()}
              className="w-full py-3.5 bg-teal-700 hover:bg-teal-800 text-white rounded-xl text-sm font-bold shadow-sm disabled:opacity-50"
            >
              {placing ? 'Confirming & Assigning Delivery Partner...' : 'Confirm Order & Dispatch Partner'}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
