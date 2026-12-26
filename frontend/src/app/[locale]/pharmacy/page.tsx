'use client';

import React, { useState, useEffect, useCallback } from 'react';
import { useRouter, useParams, useSearchParams } from 'next/navigation';
import Link from 'next/link';
import {
  Search,
  ShoppingCart,
  Pill,
  FileText,
  Truck,
  MapPin,
  Plus,
  Minus,
  Trash2,
  X,
  ShieldAlert,
  ArrowRight,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react';
import {
  browseMedicines,
  getMedicineCategories,
  MedicineItem,
  MedicineCategorySummary,
} from '@/lib/api/medicines';
import { useCartStore } from '@/stores/cartStore';

type RxFilter = 'all' | 'otc' | 'rx' | 'heavy';

export default function MedicineCatalogPage() {
  const router = useRouter();
  const params = useParams();
  const searchParams = useSearchParams();
  const locale = (params?.locale as string) || 'en';

  const initialQuery = searchParams?.get('q') || '';

  const [query, setQuery] = useState(initialQuery);
  const [debouncedQuery, setDebouncedQuery] = useState(initialQuery);
  const [selectedCategory, setSelectedCategory] = useState<string>('');
  const [rxFilter, setRxFilter] = useState<RxFilter>('all');
  const [page, setPage] = useState(1);

  const [medicines, setMedicines] = useState<MedicineItem[]>([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [categories, setCategories] = useState<MedicineCategorySummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [cartOpen, setCartOpen] = useState(false);

  const cartItems = useCartStore((s) => s.items);
  const addItem = useCartStore((s) => s.addItem);
  const updateQuantity = useCartStore((s) => s.updateQuantity);
  const removeItem = useCartStore((s) => s.removeItem);

  const cartCount = cartItems.reduce((sum, i) => sum + i.quantity, 0);
  const cartSubtotal = cartItems.reduce((sum, i) => sum + (i.mrp_inr || 0) * i.quantity, 0);

  useEffect(() => {
    getMedicineCategories()
      .then((cats) => setCategories(cats))
      .catch(() => setCategories([]));
  }, []);

  useEffect(() => {
    const t = setTimeout(() => {
      setDebouncedQuery(query);
      setPage(1);
    }, 250);
    return () => clearTimeout(t);
  }, [query]);

  const loadMedicines = useCallback(async () => {
    setLoading(true);
    try {
      const res = await browseMedicines({
        q: debouncedQuery.trim() || undefined,
        category: selectedCategory || undefined,
        prescription_type:
          rxFilter === 'otc' ? 'otc' : rxFilter === 'rx' ? 'rx' : rxFilter === 'heavy' ? 'heavy' : 'all',
        page,
        page_size: 24,
      });
      setMedicines(res.items || []);
      setTotal(res.total || 0);
      setTotalPages(res.total_pages || 1);
    } catch (err) {
      console.error('Failed to browse medicines:', err);
      setMedicines([]);
    } finally {
      setLoading(false);
    }
  }, [debouncedQuery, selectedCategory, rxFilter, page]);

  useEffect(() => {
    void loadMedicines();
  }, [loadMedicines]);

  const handleAddToCart = (med: MedicineItem) => {
    addItem({
      medicine_id: med.id,
      brand_name: med.brand_name,
      generic_name: med.generic_name,
      strength: med.strength,
      dosage_form: med.dosage_form,
      pack_size: med.pack_size,
      mrp_inr: med.mrp_inr,
      schedule_category: med.schedule_category,
      requires_prescription: med.requires_prescription,
    });
    setCartOpen(true);
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 pb-24">
      <div className="max-w-7xl mx-auto px-4 md:px-8 py-8 space-y-6">
        {/* Header */}
        <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-teal-700 mb-1">
              Indian Production Medicine Catalog
            </p>
            <h1 className="text-2xl md:text-3xl font-bold text-slate-900">
              Medicine Delivery & Dispensary
            </h1>
            <p className="text-sm text-slate-600 mt-1">
              Browse {total.toLocaleString()} active medicines produced in India across therapeutic categories, OTC self-care, and prescription-verified Schedule H/H1/X formulations.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <Link
              href={`/${locale}/prescriptions`}
              className="inline-flex items-center gap-1.5 px-3.5 py-2.5 bg-white border border-slate-300 hover:bg-slate-50 text-slate-800 rounded-xl text-xs font-semibold"
            >
              <FileText className="w-4 h-4 text-teal-700" /> My Prescriptions
            </Link>
            <Link
              href={`/${locale}/pharmacy/orders`}
              className="inline-flex items-center gap-1.5 px-3.5 py-2.5 bg-white border border-slate-300 hover:bg-slate-50 text-slate-800 rounded-xl text-xs font-semibold"
            >
              <Truck className="w-4 h-4 text-teal-700" /> My Orders
            </Link>
            <Link
              href={`/${locale}/pharmacy/nearby`}
              className="inline-flex items-center gap-1.5 px-3.5 py-2.5 bg-white border border-slate-300 hover:bg-slate-50 text-slate-800 rounded-xl text-xs font-semibold"
            >
              <MapPin className="w-4 h-4 text-teal-700" /> Nearby Pharmacies
            </Link>
            <button
              onClick={() => setCartOpen(true)}
              className="inline-flex items-center gap-2 px-4 py-2.5 bg-teal-700 hover:bg-teal-800 text-white rounded-xl text-xs font-semibold shadow-sm"
            >
              <ShoppingCart className="w-4 h-4" />
              Cart ({cartCount})
            </button>
          </div>
        </div>

        {/* Search & Prescription Filters */}
        <div className="bg-white border border-slate-200 rounded-2xl p-4 shadow-sm space-y-4">
          <div className="flex flex-col md:flex-row gap-3">
            <div className="relative flex-1">
              <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3.5" />
              <input
                type="text"
                placeholder="Search by brand, salt/composition, or indication (e.g., Dolo 650, Azithromycin, Pain, Fever)..."
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                className="w-full pl-10 pr-10 py-2.5 bg-slate-50 border border-slate-300 rounded-xl text-sm text-slate-900 focus:bg-white focus:border-teal-600 focus:outline-none"
              />
              {query && (
                <button
                  onClick={() => setQuery('')}
                  className="absolute right-3 top-3 text-slate-400 hover:text-slate-700"
                  aria-label="Clear search"
                >
                  <X className="w-4 h-4" />
                </button>
              )}
            </div>

            <div className="flex flex-wrap gap-2">
              {[
                { key: 'all', label: 'All Medicines' },
                { key: 'otc', label: 'Non-Prescribed (OTC)' },
                { key: 'rx', label: 'Prescription (Rx)' },
                { key: 'heavy', label: 'Heavy / Controlled (H1 & X)' },
              ].map((f) => (
                <button
                  key={f.key}
                  onClick={() => {
                    setRxFilter(f.key as RxFilter);
                    setPage(1);
                  }}
                  className={`px-3.5 py-2 rounded-xl text-xs font-semibold border transition-colors ${
                    rxFilter === f.key
                      ? 'bg-teal-700 text-white border-teal-700'
                      : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
                  }`}
                >
                  {f.label}
                </button>
              ))}
            </div>
          </div>

          {/* Therapeutic Category Strip */}
          <div className="flex overflow-x-auto gap-2 pb-1">
            <button
              onClick={() => {
                setSelectedCategory('');
                setPage(1);
              }}
              className={`px-3 py-1.5 rounded-full text-xs font-semibold whitespace-nowrap border transition-colors ${
                selectedCategory === ''
                  ? 'bg-slate-900 text-white border-slate-900'
                  : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-100'
              }`}
            >
              All Categories
            </button>
            {categories.map((cat) => (
              <button
                key={cat.category}
                onClick={() => {
                  setSelectedCategory(cat.category);
                  setPage(1);
                }}
                className={`px-3 py-1.5 rounded-full text-xs font-semibold whitespace-nowrap border transition-colors ${
                  selectedCategory === cat.category
                    ? 'bg-slate-900 text-white border-slate-900'
                    : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-100'
                }`}
              >
                {cat.category} ({cat.total.toLocaleString()})
              </button>
            ))}
          </div>
        </div>

        {/* Medicine Grid */}
        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="h-48 bg-white border border-slate-200 rounded-2xl animate-pulse" />
            ))}
          </div>
        ) : medicines.length === 0 ? (
          <div className="bg-white border border-slate-200 rounded-2xl p-12 text-center space-y-2">
            <Pill className="w-8 h-8 text-slate-400 mx-auto" />
            <p className="font-semibold text-slate-900">No medicines matched your filters</p>
            <p className="text-xs text-slate-500">
              Try clearing the category or prescription filter, or searching by generic salt name.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {medicines.map((med) => {
              const isOTC =
                med.regulatory_classification.toUpperCase() === 'NON_PRESCRIPTION_ELIGIBLE';
              const isHeavy = med.is_heavy_medication;
              const isRestricted = med.is_restricted;

              return (
                <div
                  key={med.id}
                  className="bg-white border border-slate-200 rounded-2xl p-5 flex flex-col justify-between gap-4 shadow-sm hover:border-teal-300 transition-colors"
                >
                  <div className="space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-[11px] font-semibold text-teal-800 bg-teal-50 border border-teal-200 px-2 py-0.5 rounded-full">
                        {med.therapeutic_category}
                      </span>
                      {isHeavy ? (
                        <span className="inline-flex items-center gap-1 text-[11px] font-semibold bg-rose-50 text-rose-700 border border-rose-200 px-2 py-0.5 rounded-full">
                          <ShieldAlert className="w-3 h-3" /> Heavy ({med.schedule_category})
                        </span>
                      ) : isOTC ? (
                        <span className="text-[11px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200 px-2 py-0.5 rounded-full">
                          OTC (No Rx Needed)
                        </span>
                      ) : (
                        <span className="text-[11px] font-semibold bg-amber-50 text-amber-800 border border-amber-200 px-2 py-0.5 rounded-full">
                          Rx Required ({med.schedule_category})
                        </span>
                      )}
                    </div>

                    <div>
                      <h3 className="text-base font-bold text-slate-900 leading-snug">
                        {med.brand_name}
                      </h3>
                      <p className="text-xs text-slate-600 mt-0.5 line-clamp-2">
                        {med.composition || med.generic_name}
                      </p>
                    </div>

                    <div className="flex flex-wrap gap-x-3 gap-y-1 text-xs text-slate-500">
                      {med.manufacturer && <span>By {med.manufacturer}</span>}
                      {med.pack_size && <span>Pack: {med.pack_size}</span>}
                    </div>
                  </div>

                  <div className="pt-3 border-t border-slate-100 flex items-center justify-between gap-2">
                    <div>
                      <div className="text-[11px] text-slate-500">MRP (India)</div>
                      <div className="text-base font-bold text-slate-900 font-mono">
                        {med.mrp_inr ? `Rs. ${med.mrp_inr.toFixed(2)}` : 'Check Pharmacy'}
                      </div>
                    </div>

                    {isOTC ? (
                      <button
                        onClick={() => handleAddToCart(med)}
                        className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-teal-700 hover:bg-teal-800 text-white rounded-xl text-xs font-semibold"
                      >
                        <Plus className="w-3.5 h-3.5" /> Add to Cart
                      </button>
                    ) : isRestricted ? (
                      <span className="text-[11px] font-semibold text-rose-700 text-right max-w-[140px]">
                        Hospital / Validated Schedule X Rx Only
                      </span>
                    ) : (
                      <button
                        onClick={() => router.push(`/${locale}/prescriptions`)}
                        className="inline-flex items-center gap-1 px-3 py-2 bg-slate-100 hover:bg-slate-200 text-slate-800 rounded-xl text-xs font-semibold"
                      >
                        Order via Rx <ArrowRight className="w-3.5 h-3.5" />
                      </button>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="flex items-center justify-between bg-white border border-slate-200 rounded-2xl p-4 shadow-sm">
            <span className="text-xs text-slate-600">
              Page {page} of {totalPages.toLocaleString()} ({total.toLocaleString()} medicines)
            </span>
            <div className="flex gap-2">
              <button
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="inline-flex items-center gap-1 px-3 py-1.5 border border-slate-300 rounded-lg text-xs font-semibold text-slate-700 disabled:opacity-40"
              >
                <ChevronLeft className="w-4 h-4" /> Previous
              </button>
              <button
                disabled={page >= totalPages}
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                className="inline-flex items-center gap-1 px-3 py-1.5 border border-slate-300 rounded-lg text-xs font-semibold text-slate-700 disabled:opacity-40"
              >
                Next <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Slide-over OTC Cart Drawer */}
      {cartOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex justify-end">
          <div className="w-full max-w-md bg-white h-full shadow-2xl border-l border-slate-200 flex flex-col">
            <div className="p-5 border-b border-slate-200 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <ShoppingCart className="w-5 h-5 text-teal-700" />
                <h2 className="text-base font-bold text-slate-900">
                  OTC Medicine Cart ({cartCount})
                </h2>
              </div>
              <button
                onClick={() => setCartOpen(false)}
                className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="flex-1 overflow-y-auto p-5 space-y-3">
              {cartItems.length === 0 ? (
                <div className="text-center py-12 space-y-2">
                  <Pill className="w-8 h-8 text-slate-300 mx-auto" />
                  <p className="text-sm font-semibold text-slate-700">Your cart is empty</p>
                  <p className="text-xs text-slate-500">
                    Add non-prescription OTC medicines from the catalog to order directly to your door via an Eucrasia delivery partner.
                  </p>
                </div>
              ) : (
                cartItems.map((item) => (
                  <div
                    key={item.medicine_id}
                    className="bg-slate-50 border border-slate-200 rounded-xl p-3.5 space-y-2"
                  >
                    <div className="flex justify-between items-start gap-2">
                      <div>
                        <p className="text-sm font-bold text-slate-900">{item.brand_name}</p>
                        <p className="text-xs text-slate-500">{item.generic_name}</p>
                      </div>
                      <button
                        onClick={() => removeItem(item.medicine_id)}
                        className="text-rose-600 hover:text-rose-800 p-1"
                        aria-label="Remove item"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                    <div className="flex justify-between items-center">
                      <span className="text-xs font-mono font-semibold text-slate-700">
                        {item.mrp_inr ? `Rs. ${(item.mrp_inr * item.quantity).toFixed(2)}` : 'MRP at checkout'}
                      </span>
                      <div className="flex items-center gap-2">
                        <button
                          onClick={() => updateQuantity(item.medicine_id, item.quantity - 1)}
                          className="w-7 h-7 rounded-lg bg-white border border-slate-300 flex items-center justify-center text-slate-700"
                        >
                          <Minus className="w-3.5 h-3.5" />
                        </button>
                        <span className="text-xs font-bold w-6 text-center">{item.quantity}</span>
                        <button
                          onClick={() => updateQuantity(item.medicine_id, item.quantity + 1)}
                          className="w-7 h-7 rounded-lg bg-white border border-slate-300 flex items-center justify-center text-slate-700"
                        >
                          <Plus className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>

            {cartItems.length > 0 && (
              <div className="p-5 border-t border-slate-200 space-y-3 bg-slate-50">
                <div className="flex justify-between text-sm font-bold text-slate-900">
                  <span>Estimated Subtotal</span>
                  <span className="font-mono">Rs. {cartSubtotal.toFixed(2)}</span>
                </div>
                <button
                  onClick={() => {
                    setCartOpen(false);
                    router.push(`/${locale}/pharmacy/direct-order`);
                  }}
                  className="w-full py-3 bg-teal-700 hover:bg-teal-800 text-white rounded-xl text-sm font-semibold flex items-center justify-center gap-2"
                >
                  Proceed to Delivery Checkout <ArrowRight className="w-4 h-4" />
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
