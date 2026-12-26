'use client';

import React, { useState, useEffect, useCallback } from 'react';
import dynamic from 'next/dynamic';
import { useRouter, useParams, useSearchParams } from 'next/navigation';
import {
  ArrowLeft,
  MapPin,
  Phone,
  Navigation,
  CheckCircle2,
  Info,
  Search,
  Crosshair,
  Clock,
  Store,
  RefreshCw,
} from 'lucide-react';
import { searchNearbyPharmacies, PharmacyResult } from '@/lib/api/pharmacy';
import { geocodeIndia, type GeocodeResult, type HealthcareFacility } from '@/lib/api/discovery';
import { useCartStore } from '@/stores/cartStore';
import { useLocationStore } from '@/stores/locationStore';

const PharmacyMap = dynamic(
  () => import('@/components/modules/emergency/EmergencyMap'),
  {
    ssr: false,
    loading: () => (
      <div className="w-full h-[360px] rounded-xl bg-[#F2EFE9] border border-[#E5E0D5] flex items-center justify-center text-xs text-slate-500">
        Loading nearby medical shop map...
      </div>
    ),
  }
);

const INDIA_CITY_PRESETS = [
  { label: 'Chennai', lat: 13.0827, lng: 80.2707 },
  { label: 'Bengaluru', lat: 12.9716, lng: 77.5946 },
  { label: 'Coimbatore', lat: 11.0168, lng: 76.9558 },
  { label: 'Mumbai', lat: 19.076, lng: 72.8777 },
  { label: 'New Delhi', lat: 28.6139, lng: 77.209 },
  { label: 'Hyderabad', lat: 17.385, lng: 78.4867 },
  { label: 'Kochi', lat: 9.9312, lng: 76.2673 },
];

export default function NearbyPharmacyPage() {
  const router = useRouter();
  const params = useParams();
  const searchParams = useSearchParams();
  const locale = (params?.locale as string) || 'en';

  const medicineName = searchParams?.get('name');
  const setSelectedPharmacy = useCartStore((s) => s.setSelectedPharmacy);
  const storedLoc = useLocationStore((s) => ({
    lat: s.lat,
    lng: s.lng,
    label: s.label,
    setLocation: s.setLocation,
  }));

  const [lat, setLat] = useState<number>(storedLoc.lat ?? 13.0827);
  const [lng, setLng] = useState<number>(storedLoc.lng ?? 80.2707);
  const [locationLabel, setLocationLabel] = useState<string>(
    storedLoc.label || 'Chennai Central (Default)'
  );
  const [radiusKm, setRadiusKm] = useState<number>(10);
  const [pharmacies, setPharmacies] = useState<PharmacyResult[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [only24_7, setOnly24_7] = useState(false);
  const [shopFilter, setShopFilter] = useState('');

  const [placeQuery, setPlaceQuery] = useState('');
  const [placeResults, setPlaceResults] = useState<GeocodeResult[]>([]);
  const [searchingPlace, setSearchingPlace] = useState(false);

  const detectGps = useCallback(() => {
    if (typeof window === 'undefined' || !navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const nextLat = pos.coords.latitude;
        const nextLng = pos.coords.longitude;
        setLat(nextLat);
        setLng(nextLng);
        setLocationLabel(`Current GPS (${nextLat.toFixed(4)}, ${nextLng.toFixed(4)})`);
        storedLoc.setLocation(nextLat, nextLng, {
          accuracy: pos.coords.accuracy,
          label: 'Device GPS',
          source: 'gps',
        });
      },
      () => {},
      { timeout: 6000, maximumAge: 60000 }
    );
  }, []);

  useEffect(() => {
    if (storedLoc.lat == null || storedLoc.lng == null) {
      detectGps();
    }
  }, [detectGps, storedLoc.lat, storedLoc.lng]);

  const fetchPharmacies = useCallback(async () => {
    setLoading(true);
    try {
      const results = await searchNearbyPharmacies(lat, lng, radiusKm);
      setPharmacies(results);
      if (results.length > 0) setSelectedId(results[0].id);
    } catch (err) {
      console.error('Failed to fetch pharmacies', err);
    } finally {
      setLoading(false);
    }
  }, [lat, lng, radiusKm]);

  useEffect(() => {
    void fetchPharmacies();
  }, [fetchPharmacies]);

  const handlePlaceSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    const q = placeQuery.trim();
    if (q.length < 2) return;
    setSearchingPlace(true);
    try {
      const res = await geocodeIndia(q);
      setPlaceResults(res);
    } catch {
      setPlaceResults([]);
    } finally {
      setSearchingPlace(false);
    }
  };

  const applyLocation = (nextLat: number, nextLng: number, label: string) => {
    setLat(nextLat);
    setLng(nextLng);
    setLocationLabel(label);
    setPlaceResults([]);
    storedLoc.setLocation(nextLat, nextLng, { label, source: 'search' });
  };

  const filteredPharmacies = pharmacies.filter((p) => {
    if (only24_7 && !p.is_24_7) return false;
    if (shopFilter.trim()) {
      const q = shopFilter.trim().toLowerCase();
      if (!p.name.toLowerCase().includes(q) && !p.address.toLowerCase().includes(q)) {
        return false;
      }
    }
    return true;
  });

  const mapFacilities: HealthcareFacility[] = filteredPharmacies.slice(0, 45).map((p) => ({
    id: p.id,
    name: p.name,
    address: p.address,
    distance_km: p.distance_km,
    distance_type: (p.distance_type as 'road' | 'straight_line') || 'straight_line',
    drive_time_mins: p.drive_time_mins,
    specialties: [p.verification_status === 'ACTIVE_PARTNER' ? 'Active Partner' : 'Pharmacy / Medical Shop'],
    emergency_capable: false,
    contact_number: p.phone,
    lat: p.lat,
    lng: p.lng,
    facility_type: 'pharmacy',
    source: p.source,
  }));

  const handleSelectPharmacy = (pharmacy: PharmacyResult) => {
    setSelectedPharmacy({
      id: pharmacy.id,
      name: pharmacy.name,
      address: pharmacy.address,
      phone: pharmacy.phone,
      lat: pharmacy.lat,
      lng: pharmacy.lng,
    });
    if (medicineName) {
      router.push(
        `/${locale}/pharmacy/direct-order?medicine=${encodeURIComponent(medicineName)}`
      );
    } else {
      router.push(`/${locale}/pharmacy/direct-order`);
    }
  };

  return (
    <div className="min-h-screen bg-[#FAF8F5] text-slate-900 pb-24">
      <div className="max-w-7xl mx-auto p-4 md:p-8 space-y-6">
        <div className="bg-white border border-[#E5E0D5] rounded-2xl p-6 shadow-sm space-y-5">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div>
              <button
                onClick={() => router.push(`/${locale}/pharmacy`)}
                className="inline-flex items-center gap-1 text-xs font-semibold text-[#0F4C3A] hover:underline mb-1"
              >
                <ArrowLeft className="w-3.5 h-3.5" /> Back to Medicine Catalog
              </button>
              <h1 className="text-2xl font-bold text-slate-900">
                Nearby Pharmacies &amp; Medical Shops
              </h1>
              <p className="text-xs text-slate-600 mt-1">
                Location: <span className="font-semibold text-slate-900">{locationLabel}</span> |{' '}
                Showing <span className="font-bold text-[#0F4C3A]">{filteredPharmacies.length}</span>{' '}
                dispensaries and medical stores within {radiusKm} km
                {medicineName ? ` for ${medicineName}` : ''}.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={detectGps}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-[#0F4C3A] hover:bg-[#0B3B2D] text-white text-xs font-semibold rounded-lg"
              >
                <Crosshair className="w-3.5 h-3.5" /> Use My GPS
              </button>
              <button
                type="button"
                onClick={() => void fetchPharmacies()}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-[#F2EFE9] border border-[#E5E0D5] text-slate-800 text-xs font-semibold rounded-lg hover:bg-slate-200"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} /> Refresh
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-3 items-start pt-3 border-t border-[#F2EFE9]">
            <form onSubmit={handlePlaceSearch} className="lg:col-span-5 relative">
              <div className="flex gap-2">
                <div className="relative flex-1">
                  <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    type="text"
                    value={placeQuery}
                    onChange={(e) => setPlaceQuery(e.target.value)}
                    placeholder="Enter Indian locality, city, or PIN code..."
                    className="w-full pl-9 pr-3 py-2 text-xs bg-[#FAF8F5] border border-[#D4CEC1] rounded-lg focus:border-[#0F4C3A] focus:outline-none"
                  />
                </div>
                <button
                  type="submit"
                  disabled={searchingPlace}
                  className="px-4 py-2 bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold rounded-lg disabled:opacity-50"
                >
                  {searchingPlace ? 'Finding...' : 'Set Area'}
                </button>
              </div>
              {placeResults.length > 0 && (
                <div className="mt-1 bg-white border border-[#E5E0D5] rounded-xl shadow-lg divide-y divide-slate-100 max-h-52 overflow-y-auto z-20 relative">
                  {placeResults.map((item, idx) => (
                    <button
                      key={idx}
                      type="button"
                      onClick={() =>
                        applyLocation(
                          item.lat,
                          item.lng,
                          item.display_name.split(',').slice(0, 2).join(', ')
                        )
                      }
                      className="w-full text-left px-3 py-2 text-xs text-slate-700 hover:bg-[#FAF8F5]"
                    >
                      {item.display_name}
                    </button>
                  ))}
                </div>
              )}
            </form>

            <div className="lg:col-span-4 flex flex-wrap gap-1.5">
              {INDIA_CITY_PRESETS.map((city) => (
                <button
                  key={city.label}
                  type="button"
                  onClick={() => applyLocation(city.lat, city.lng, city.label)}
                  className={`px-2.5 py-1.5 rounded-lg text-xs font-semibold border ${
                    locationLabel === city.label
                      ? 'bg-[#0F4C3A]/10 border-[#0F4C3A] text-[#0F4C3A]'
                      : 'bg-[#FAF8F5] border-[#E5E0D5] text-slate-700 hover:bg-[#F2EFE9]'
                  }`}
                >
                  {city.label}
                </button>
              ))}
            </div>

            <div className="lg:col-span-3 flex items-center gap-2">
              <div className="flex gap-1">
                {[3, 5, 10, 15, 25].map((r) => (
                  <button
                    key={r}
                    type="button"
                    onClick={() => setRadiusKm(r)}
                    className={`px-2 py-1.5 text-xs font-semibold rounded-lg border ${
                      radiusKm === r
                        ? 'bg-[#0F4C3A] text-white border-[#0F4C3A]'
                        : 'bg-white text-slate-700 border-[#E5E0D5]'
                    }`}
                  >
                    {r}km
                  </button>
                ))}
              </div>
              <label className="inline-flex items-center gap-1 text-xs font-semibold text-slate-700 cursor-pointer shrink-0">
                <input
                  type="checkbox"
                  checked={only24_7}
                  onChange={(e) => setOnly24_7(e.target.checked)}
                  className="rounded border-slate-300 text-[#0F4C3A]"
                />
                24/7
              </label>
            </div>
          </div>
        </div>

        <div className="bg-white border border-[#E5E0D5] p-3.5 rounded-xl text-xs text-slate-700 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Info className="w-4 h-4 text-[#0F4C3A] shrink-0" />
            <span>
              All nearby pharmacies, chemist shops, and Eucrasia partner dispensaries in your area are listed below. Select one to route delivery.
            </span>
          </div>
          <div className="relative w-full sm:w-64 shrink-0">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={shopFilter}
              onChange={(e) => setShopFilter(e.target.value)}
              placeholder="Filter by pharmacy or street..."
              className="w-full pl-8 pr-3 py-1.5 text-xs bg-[#FAF8F5] border border-[#D4CEC1] rounded-lg focus:border-[#0F4C3A] focus:outline-none"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          <div className="lg:col-span-7 space-y-3">
            {loading ? (
              <div className="space-y-3">
                {[1, 2, 3, 4].map((i) => (
                  <div
                    key={i}
                    className="h-36 bg-white border border-[#E5E0D5] rounded-2xl animate-pulse"
                  />
                ))}
              </div>
            ) : filteredPharmacies.length > 0 ? (
              <div className="space-y-3">
                {filteredPharmacies.map((pharmacy) => {
                  const isSelected = selectedId === pharmacy.id;
                  return (
                    <div
                      key={pharmacy.id}
                      onClick={() => setSelectedId(pharmacy.id)}
                      className={`bg-white border rounded-2xl p-5 flex flex-col justify-between shadow-xs transition-all cursor-pointer ${
                        isSelected
                          ? 'border-[#0F4C3A] ring-1 ring-[#0F4C3A]/20'
                          : 'border-[#E5E0D5] hover:border-[#0F4C3A]/50'
                      }`}
                    >
                      <div className="space-y-2 mb-4">
                        <div className="flex justify-between items-start gap-3">
                          <div className="space-y-1">
                            <div className="flex flex-wrap items-center gap-2">
                              <h3 className="font-bold text-slate-900 text-base">{pharmacy.name}</h3>
                              {pharmacy.verification_status === 'ACTIVE_PARTNER' ? (
                                <span className="px-2 py-0.5 bg-emerald-50 text-emerald-900 border border-emerald-200 rounded-full text-[11px] font-semibold inline-flex items-center gap-1">
                                  <Store className="w-3 h-3" /> Active Partner
                                </span>
                              ) : (
                                <span className="px-2 py-0.5 bg-[#F2EFE9] text-slate-700 border border-[#E5E0D5] rounded-full text-[11px] font-semibold">
                                  Local Medical Shop
                                </span>
                              )}
                              {pharmacy.is_24_7 && (
                                <span className="px-2 py-0.5 bg-amber-50 text-amber-900 border border-amber-200 rounded-full text-[11px] font-semibold">
                                  24/7
                                </span>
                              )}
                            </div>
                          </div>
                          <div className="text-right shrink-0">
                            <span className="text-xs font-bold font-mono text-[#0F4C3A] bg-[#0F4C3A]/10 px-2.5 py-1 rounded-lg border border-[#0F4C3A]/20 block">
                              {pharmacy.distance_km.toFixed(1)} km
                            </span>
                            {pharmacy.drive_time_mins && (
                              <span className="text-[11px] text-slate-500 inline-flex items-center gap-1 mt-1">
                                <Clock className="w-3 h-3" /> {pharmacy.drive_time_mins} min road
                              </span>
                            )}
                          </div>
                        </div>

                        <p className="text-xs text-slate-600 flex items-start gap-1.5">
                          <MapPin className="w-3.5 h-3.5 text-slate-400 shrink-0 mt-0.5" />
                          <span>{pharmacy.address}</span>
                        </p>

                        {pharmacy.phone && (
                          <p className="text-xs text-slate-700 inline-flex items-center gap-1 font-medium">
                            <Phone className="w-3 h-3 text-[#0F4C3A]" /> {pharmacy.phone}
                          </p>
                        )}
                      </div>

                      <div className="flex flex-wrap gap-2 pt-3 border-t border-[#F2EFE9]">
                        {pharmacy.phone && (
                          <a
                            href={`tel:${pharmacy.phone}`}
                            onClick={(e) => e.stopPropagation()}
                            className="px-3 py-2 bg-white border border-[#D4CEC1] hover:bg-[#FAF8F5] text-slate-800 rounded-xl text-xs font-semibold inline-flex items-center justify-center gap-1"
                          >
                            <Phone className="w-3.5 h-3.5" /> Call
                          </a>
                        )}
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            window.open(
                              `https://www.google.com/maps/dir/?api=1&destination=${pharmacy.lat},${pharmacy.lng}`,
                              '_blank'
                            );
                          }}
                          className="px-3 py-2 bg-white border border-[#D4CEC1] hover:bg-[#FAF8F5] text-slate-800 rounded-xl text-xs font-semibold inline-flex items-center justify-center gap-1"
                        >
                          <Navigation className="w-3.5 h-3.5" /> Directions
                        </button>
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            handleSelectPharmacy(pharmacy);
                          }}
                          className="flex-1 px-4 py-2 bg-[#0F4C3A] hover:bg-[#0B3B2D] text-white rounded-xl text-xs font-semibold inline-flex items-center justify-center gap-1.5"
                        >
                          <CheckCircle2 className="w-3.5 h-3.5" /> Select Pharmacy for Order
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="bg-white border border-[#E5E0D5] rounded-2xl p-12 text-center text-sm text-slate-600">
                No pharmacies matched your filter within {radiusKm} km. Try expanding to 25 km or clearing the text filter.
              </div>
            )}
          </div>

          <div className="lg:col-span-5 lg:sticky lg:top-6 bg-white border border-[#E5E0D5] rounded-2xl p-3.5 shadow-sm space-y-2.5">
            <div className="flex items-center justify-between px-1">
              <span className="text-xs font-bold text-slate-800">Medical Shop Sector Map</span>
              <span className="text-[11px] text-slate-500">
                Showing {Math.min(filteredPharmacies.length, 45)} pins
              </span>
            </div>
            <PharmacyMap
              centerLat={lat}
              centerLng={lng}
              radiusKm={radiusKm}
              centerLabel={locationLabel}
              hospitals={mapFacilities}
              selectedFacilityId={selectedId}
              onSelectFacility={(f) => setSelectedId(f.id)}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
