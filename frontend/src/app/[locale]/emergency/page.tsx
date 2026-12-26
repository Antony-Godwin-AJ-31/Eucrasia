"use client";

import React, { useState, useEffect, useCallback, useRef } from 'react';
import dynamic from 'next/dynamic';
import { useSearchParams } from 'next/navigation';
import {
  PhoneCall,
  MapPin,
  Navigation,
  Search,
  AlertCircle,
  RefreshCw,
  Building2,
  Ambulance,
  Crosshair,
  Clock,
  ExternalLink,
} from 'lucide-react';
import {
  getNearbyHospitals,
  getNearbyAmbulances,
  geocodeIndia,
  type HealthcareFacility,
  type AmbulanceService,
  type GeocodeResult,
} from '@/lib/api/discovery';
import { useLocationStore } from '@/stores/locationStore';

const EmergencyMap = dynamic(
  () => import('@/components/modules/emergency/EmergencyMap'),
  {
    ssr: false,
    loading: () => (
      <div className="w-full h-[380px] rounded-xl bg-slate-100 border border-slate-200 flex items-center justify-center text-sm text-slate-500">
        Loading interactive emergency map...
      </div>
    ),
  }
);

const INDIA_CITY_PRESETS = [
  { label: 'Chennai', lat: 13.0630, lng: 80.2518 },
  { label: 'Bengaluru', lat: 12.9585, lng: 77.6489 },
  { label: 'Mumbai', lat: 19.0510, lng: 72.8286 },
  { label: 'New Delhi', lat: 28.5672, lng: 77.2100 },
  { label: 'Hyderabad', lat: 17.4220, lng: 78.4521 },
  { label: 'Kolkata', lat: 22.5396, lng: 88.3422 },
  { label: 'Kochi', lat: 10.0329, lng: 76.2923 },
];

const SPECIALTY_FILTERS = [
  { value: 'all', label: 'All Specialties' },
  { value: 'Emergency', label: 'Emergency / Trauma' },
  { value: 'Cardiology', label: 'Cardiology / Heart' },
  { value: 'Neurology', label: 'Neurology / Stroke' },
  { value: 'Pediatrics', label: 'Pediatrics' },
  { value: 'Orthopedics', label: 'Orthopedics' },
  { value: 'Maternity', label: 'Maternity' },
];

export default function EmergencyPage() {
  const searchParams = useSearchParams();
  const urlLat = searchParams?.get('lat');
  const urlLng = searchParams?.get('lng');
  const urlLabel = searchParams?.get('label');
  const patientName = searchParams?.get('patientName');

  const storedLoc = useLocationStore((s) => ({
    lat: s.lat,
    lng: s.lng,
    label: s.label,
    source: s.source,
    setLocation: s.setLocation,
  }));

  const [lat, setLat] = useState<number | null>(null);
  const [lng, setLng] = useState<number | null>(null);
  const [locationLabel, setLocationLabel] = useState<string>('Detecting location...');
  const [gpsStatus, setGpsStatus] = useState<'detecting' | 'ready' | 'needs_selection'>('detecting');
  const [gpsMessage, setGpsMessage] = useState<string>('');

  const [radiusKm, setRadiusKm] = useState<number>(10);
  const [specialtyFilter, setSpecialtyFilter] = useState<string>('all');
  const [facilityTypeFilter, setFacilityTypeFilter] = useState<string>('all');
  const [nameQuery, setNameQuery] = useState<string>('');
  const [activeTab, setActiveTab] = useState<'hospitals' | 'ambulances'>('hospitals');

  const [hospitals, setHospitals] = useState<HealthcareFacility[]>([]);
  const [ambulances, setAmbulances] = useState<AmbulanceService[]>([]);
  const [selectedFacilityId, setSelectedFacilityId] = useState<string | null>(null);

  const [loadingHospitals, setLoadingHospitals] = useState<boolean>(false);
  const [loadingAmbulances, setLoadingAmbulances] = useState<boolean>(false);
  const [hospitalError, setHospitalError] = useState<string | null>(null);
  const [ambulanceError, setAmbulanceError] = useState<string | null>(null);

  const [searchQuery, setSearchQuery] = useState<string>('');
  const [searchResults, setSearchResults] = useState<GeocodeResult[]>([]);
  const [searchingPlace, setSearchingPlace] = useState<boolean>(false);

  const abortRef = useRef<AbortController | null>(null);

  const detectDeviceGps = useCallback(() => {
    if (typeof window === 'undefined' || !navigator.geolocation) {
      setGpsStatus('needs_selection');
      setGpsMessage('Geolocation is unavailable in this browser. Search your city or select a location below.');
      return;
    }

    setGpsStatus('detecting');
    setGpsMessage('');
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const nextLat = pos.coords.latitude;
        const nextLng = pos.coords.longitude;
        setLat(nextLat);
        setLng(nextLng);
        setLocationLabel(`Current GPS (${nextLat.toFixed(4)}, ${nextLng.toFixed(4)})`);
        setGpsStatus('ready');
        storedLoc.setLocation(nextLat, nextLng, {
          accuracy: pos.coords.accuracy,
          label: 'Device GPS',
          source: 'gps',
        });
      },
      (err) => {
        setGpsStatus('needs_selection');
        if (err.code === err.PERMISSION_DENIED) {
          setGpsMessage('Location permission was denied. Please search your area or select a city below.');
        } else {
          setGpsMessage('Unable to lock GPS quickly. Please search your area or pick a city below.');
        }
      },
      { enableHighAccuracy: true, timeout: 8000, maximumAge: 15000 }
    );
  }, []);

  // Initialize coordinates: URL params (from Caregiver) -> Locked SOS GPS -> Auto-detect GPS
  useEffect(() => {
    if (urlLat && urlLng) {
      const parsedLat = parseFloat(urlLat);
      const parsedLng = parseFloat(urlLng);
      if (!Number.isNaN(parsedLat) && !Number.isNaN(parsedLng)) {
        setLat(parsedLat);
        setLng(parsedLng);
        setLocationLabel(urlLabel || (patientName ? `${patientName} GPS Location` : 'Patient Shared GPS'));
        setGpsStatus('ready');
        return;
      }
    }

    if (storedLoc.lat != null && storedLoc.lng != null) {
      setLat(storedLoc.lat);
      setLng(storedLoc.lng);
      setLocationLabel(storedLoc.label || `Current GPS (${storedLoc.lat.toFixed(4)}, ${storedLoc.lng.toFixed(4)})`);
      setGpsStatus('ready');
      return;
    }

    detectDeviceGps();
  }, [urlLat, urlLng, urlLabel, patientName]);

  const fetchDiscovery = useCallback(async () => {
    if (lat == null || lng == null) return;

    if (abortRef.current) {
      abortRef.current.abort();
    }
    const controller = new AbortController();
    abortRef.current = controller;

    setLoadingHospitals(true);
    setLoadingAmbulances(true);
    setHospitalError(null);
    setAmbulanceError(null);

    // Fetch independently so one failure does not wipe out the other
    getNearbyHospitals(lat, lng, specialtyFilter, radiusKm, controller.signal, facilityTypeFilter)
      .then((data) => {
        if (!controller.signal.aborted) {
          setHospitals(data);
          setSelectedFacilityId(data.length > 0 ? data[0].id : null);
        }
      })
      .catch((err) => {
        if (!controller.signal.aborted && err?.name !== 'CanceledError') {
          setHospitals([]);
          setHospitalError('Could not load nearby hospitals right now. Please tap Retry.');
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoadingHospitals(false);
      });

    getNearbyAmbulances(lat, lng, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) {
          setAmbulances(data);
        }
      })
      .catch((err) => {
        if (!controller.signal.aborted && err?.name !== 'CanceledError') {
          setAmbulances([]);
          setAmbulanceError('Could not load emergency desks right now. National helplines 112 and 108 remain active above.');
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoadingAmbulances(false);
      });
  }, [lat, lng, specialtyFilter, radiusKm, facilityTypeFilter]);

  useEffect(() => {
    if (lat != null && lng != null) {
      void fetchDiscovery();
    }
    return () => {
      if (abortRef.current) abortRef.current.abort();
    };
  }, [fetchDiscovery]);

  const handlePlaceSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    const q = searchQuery.trim();
    if (q.length < 2) return;
    setSearchingPlace(true);
    try {
      const results = await geocodeIndia(q);
      setSearchResults(results);
    } catch {
      setSearchResults([]);
    } finally {
      setSearchingPlace(false);
    }
  };

  const selectCoordinates = (newLat: number, newLng: number, label: string) => {
    setLat(newLat);
    setLng(newLng);
    setLocationLabel(label);
    setGpsStatus('ready');
    setGpsMessage('');
    setSearchResults([]);
    storedLoc.setLocation(newLat, newLng, { label, source: 'search' });
  };

  return (
    <div className="min-h-screen bg-[#FAF8F5] text-slate-900 px-4 sm:px-6 lg:px-8 py-6">
      <div className="max-w-7xl mx-auto space-y-6">
        {/* Always-On India Emergency Quick-Dial Banner */}
        <section className="bg-red-50 border border-red-200 rounded-2xl p-4 sm:p-5">
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
            <div className="flex items-start gap-3">
              <div className="w-10 h-10 rounded-xl bg-red-600 text-white flex items-center justify-center shrink-0">
                <PhoneCall className="w-5 h-5" />
              </div>
              <div>
                <h1 className="text-lg sm:text-xl font-bold text-slate-900">
                  Emergency Care, Nearby Hospitals &amp; Clinics (India)
                </h1>
                <p className="text-sm text-slate-600">
                  {patientName
                    ? `Showing emergency care near ${patientName}'s shared coordinates.`
                    : 'Direct national helplines dial immediately even if data connectivity is limited.'}
                </p>
              </div>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 shrink-0">
              <a
                href="tel:112"
                className="flex items-center justify-center gap-2 px-4 py-2.5 bg-red-600 hover:bg-red-700 text-white font-semibold rounded-xl text-sm transition-colors shadow-sm"
              >
                <PhoneCall className="w-4 h-4" />
                <span>Call 112 (ERSS)</span>
              </a>
              <a
                href="tel:108"
                className="flex items-center justify-center gap-2 px-4 py-2.5 bg-white hover:bg-red-100 text-red-700 border border-red-300 font-semibold rounded-xl text-sm transition-colors"
              >
                <Ambulance className="w-4 h-4" />
                <span>Call 108</span>
              </a>
              <a
                href="tel:102"
                className="flex items-center justify-center gap-2 px-4 py-2.5 bg-white hover:bg-slate-100 text-slate-800 border border-slate-300 font-semibold rounded-xl text-sm transition-colors"
              >
                <PhoneCall className="w-4 h-4 text-teal-700" />
                <span>Call 102</span>
              </a>
              <a
                href="tel:104"
                className="flex items-center justify-center gap-2 px-4 py-2.5 bg-white hover:bg-slate-100 text-slate-800 border border-slate-300 font-semibold rounded-xl text-sm transition-colors"
              >
                <PhoneCall className="w-4 h-4 text-blue-700" />
                <span>Helpline 104</span>
              </a>
            </div>
          </div>
        </section>

        {/* Location Controls & Search */}
        <section className="bg-white border border-slate-200 rounded-2xl p-4 sm:p-5 shadow-sm space-y-4">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="flex items-center gap-2.5">
              <MapPin className="w-5 h-5 text-teal-700 shrink-0" />
              <div>
                <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Active Search Location
                </div>
                <div className="text-sm font-semibold text-slate-900">
                  {gpsStatus === 'detecting' ? 'Requesting high-accuracy device GPS...' : locationLabel}
                </div>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={detectDeviceGps}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-teal-700 hover:bg-teal-800 text-white text-xs font-semibold rounded-lg transition-colors"
              >
                <Crosshair className="w-3.5 h-3.5" />
                <span>Use My GPS</span>
              </button>

              {lat != null && lng != null && (
                <button
                  type="button"
                  onClick={() => void fetchDiscovery()}
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold rounded-lg transition-colors border border-slate-200"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${loadingHospitals ? 'animate-spin' : ''}`} />
                  <span>Refresh</span>
                </button>
              )}
            </div>
          </div>

          {gpsMessage && (
            <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 text-xs font-medium flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0 text-amber-600" />
              <span>{gpsMessage}</span>
            </div>
          )}

          {/* Search Locality / City / Pincode + Presets */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-3 items-start">
            <form onSubmit={handlePlaceSearch} className="lg:col-span-5 relative">
              <div className="flex gap-2">
                <div className="relative flex-1">
                  <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    type="text"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="Search Indian locality, city, or PIN code..."
                    className="w-full pl-9 pr-3 py-2 text-sm bg-slate-50 border border-slate-200 rounded-lg text-slate-900 placeholder:text-slate-400 focus:outline-none focus:border-teal-600 focus:bg-white"
                  />
                </div>
                <button
                  type="submit"
                  disabled={searchingPlace}
                  className="px-4 py-2 bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold rounded-lg transition-colors disabled:opacity-50"
                >
                  {searchingPlace ? 'Finding...' : 'Search'}
                </button>
              </div>

              {searchResults.length > 0 && (
                <div className="mt-1 bg-white border border-slate-200 rounded-xl shadow-lg divide-y divide-slate-100 max-h-56 overflow-y-auto z-20 relative">
                  {searchResults.map((item, idx) => (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => selectCoordinates(item.lat, item.lng, item.display_name.split(',').slice(0, 2).join(', '))}
                      className="w-full text-left px-3.5 py-2.5 text-xs text-slate-700 hover:bg-slate-50 transition-colors"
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
                  onClick={() => selectCoordinates(city.lat, city.lng, city.label)}
                  className={`px-2.5 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
                    locationLabel === city.label
                      ? 'bg-teal-50 border-teal-600 text-teal-800'
                      : 'bg-slate-50 border-slate-200 text-slate-600 hover:bg-slate-100'
                  }`}
                >
                  {city.label}
                </button>
              ))}
            </div>

            <div className="lg:col-span-3 flex gap-2">
              <select
                value={specialtyFilter}
                onChange={(e) => setSpecialtyFilter(e.target.value)}
                aria-label="Specialty filter"
                className="flex-1 px-2.5 py-2 text-xs bg-white border border-slate-200 rounded-lg text-slate-800 focus:outline-none focus:border-teal-600"
              >
                {SPECIALTY_FILTERS.map((f) => (
                  <option key={f.value} value={f.value}>
                    {f.label}
                  </option>
                ))}
              </select>

              <select
                value={radiusKm}
                onChange={(e) => setRadiusKm(Number(e.target.value))}
                aria-label="Search radius"
                className="w-24 px-2.5 py-2 text-xs bg-white border border-slate-200 rounded-lg text-slate-800 focus:outline-none focus:border-teal-600"
              >
                <option value={5}>5 km</option>
                <option value={10}>10 km</option>
                <option value={20}>20 km</option>
                <option value={35}>35 km</option>
              </select>
            </div>
          </div>
        </section>

        {/* Main Content: Map + Facility / Ambulance Tabs */}
        {lat == null || lng == null ? (
          <div className="bg-white border border-slate-200 rounded-2xl p-10 text-center text-slate-600">
            <MapPin className="w-8 h-8 text-slate-400 mx-auto mb-3" />
            <p className="text-sm font-medium text-slate-800">
              Select a location or allow GPS permission to load nearby hospitals and emergency contacts.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            {/* Results Column */}
            <div className="lg:col-span-7 space-y-4">
              {/* Tabs */}
              <div className="flex bg-white border border-slate-200 p-1 rounded-xl">
                <button
                  type="button"
                  onClick={() => setActiveTab('hospitals')}
                  className={`flex-1 py-2.5 px-4 rounded-lg text-xs font-semibold flex items-center justify-center gap-2 transition-colors ${
                    activeTab === 'hospitals'
                      ? 'bg-teal-700 text-white shadow-sm'
                      : 'text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  <Building2 className="w-4 h-4" />
                  <span>Hospitals &amp; Clinics ({hospitals.length})</span>
                </button>
                <button
                  type="button"
                  onClick={() => setActiveTab('ambulances')}
                  className={`flex-1 py-2.5 px-4 rounded-lg text-xs font-semibold flex items-center justify-center gap-2 transition-colors ${
                    activeTab === 'ambulances'
                      ? 'bg-red-600 text-white shadow-sm'
                      : 'text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  <Ambulance className="w-4 h-4" />
                  <span>Ambulance &amp; Helplines ({ambulances.length})</span>
                </button>
              </div>

              {activeTab === 'hospitals' && (
                <div className="bg-white border border-[#E5E0D5] rounded-xl p-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2.5">
                  <div className="flex flex-wrap gap-1.5">
                    {[
                      { id: 'all', label: 'All Facilities' },
                      { id: 'hospital', label: 'Hospitals' },
                      { id: 'clinic', label: 'Clinics' },
                      { id: 'doctor', label: 'Doctors' },
                    ].map((ft) => (
                      <button
                        key={ft.id}
                        type="button"
                        onClick={() => setFacilityTypeFilter(ft.id)}
                        className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition-colors ${
                          facilityTypeFilter === ft.id
                            ? 'bg-[#0F4C3A] text-white border-[#0F4C3A]'
                            : 'bg-[#FAF8F5] text-slate-700 border-[#E5E0D5] hover:bg-[#F2EFE9]'
                        }`}
                      >
                        {ft.label}
                      </button>
                    ))}
                  </div>
                  <div className="relative sm:w-52">
                    <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
                    <input
                      type="text"
                      value={nameQuery}
                      onChange={(e) => setNameQuery(e.target.value)}
                      placeholder="Filter by name..."
                      className="w-full pl-8 pr-2.5 py-1.5 text-xs bg-[#FAF8F5] border border-[#D4CEC1] rounded-lg focus:border-[#0F4C3A] focus:outline-none"
                    />
                  </div>
                </div>
              )}

              {activeTab === 'hospitals' && (() => {
                const visibleHospitals = nameQuery.trim()
                  ? hospitals.filter(
                      (h) =>
                        h.name.toLowerCase().includes(nameQuery.trim().toLowerCase()) ||
                        h.address.toLowerCase().includes(nameQuery.trim().toLowerCase())
                    )
                  : hospitals;
                return (
                <div className="space-y-3">
                  {hospitalError && (
                    <div className="p-4 bg-red-50 border border-red-200 rounded-xl flex items-center justify-between text-xs text-red-800">
                      <span>{hospitalError}</span>
                      <button
                        type="button"
                        onClick={() => void fetchDiscovery()}
                        className="px-3 py-1.5 bg-red-600 text-white font-semibold rounded-lg"
                      >
                        Retry
                      </button>
                    </div>
                  )}

                  {loadingHospitals && visibleHospitals.length === 0 ? (
                    <div className="space-y-3">
                      {[1, 2, 3].map((n) => (
                        <div key={n} className="h-28 bg-white border border-slate-200 rounded-xl animate-pulse" />
                      ))}
                    </div>
                  ) : visibleHospitals.length === 0 ? (
                    <div className="bg-white border border-slate-200 rounded-2xl p-8 text-center">
                      <p className="text-sm font-semibold text-slate-800">
                        No hospitals or clinics matched your filters within {radiusKm} km.
                      </p>
                      <p className="text-xs text-slate-500 mt-1">
                        Try expanding the search radius or resetting filters.
                      </p>
                    </div>
                  ) : (
                    visibleHospitals.map((facility) => {
                      const isSelected = facility.id === selectedFacilityId;
                      const ftype = (facility.facility_type || 'hospital').toLowerCase();
                      return (
                        <div
                          key={facility.id}
                          onClick={() => setSelectedFacilityId(facility.id)}
                          className={`bg-white rounded-xl p-4 sm:p-5 border transition-colors cursor-pointer ${
                            isSelected
                              ? 'border-[#0F4C3A] ring-1 ring-[#0F4C3A]/20 shadow-sm'
                              : 'border-[#E5E0D5] hover:border-slate-300'
                          }`}
                        >
                          <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                            <div className="space-y-1.5">
                              <div className="flex flex-wrap items-center gap-2">
                                <h3 className="text-base font-bold text-slate-900">{facility.name}</h3>
                                <span
                                  className={`px-2 py-0.5 text-[11px] font-semibold rounded-md border ${
                                    ftype === 'doctor'
                                      ? 'bg-blue-50 text-blue-800 border-blue-200'
                                      : ftype === 'clinic'
                                        ? 'bg-emerald-50 text-emerald-900 border-emerald-200'
                                        : 'bg-rose-50 text-rose-800 border-rose-200'
                                  }`}
                                >
                                  {ftype === 'doctor' ? 'Doctor' : ftype === 'clinic' ? 'Clinic' : 'Hospital'}
                                </span>
                                {facility.emergency_capable && (
                                  <span className="px-2 py-0.5 text-[11px] font-semibold bg-red-50 text-red-700 border border-red-200 rounded-md">
                                    Emergency Capable
                                  </span>
                                )}
                                <span className="px-2 py-0.5 text-[11px] font-medium bg-slate-100 text-slate-600 rounded-md">
                                  {facility.source === 'verified_india_directory' ? 'Verified Directory' : 'Live Map POI'}
                                </span>
                              </div>
                              <p className="text-xs text-slate-600">{facility.address}</p>
                              <div className="flex flex-wrap gap-1.5 pt-1">
                                {facility.specialties.slice(0, 4).map((sp) => (
                                  <span
                                    key={sp}
                                    className="px-2 py-0.5 bg-teal-50 text-teal-800 text-[11px] font-medium rounded"
                                  >
                                    {sp}
                                  </span>
                                ))}
                              </div>
                            </div>

                            <div className="sm:text-right shrink-0 space-y-1">
                              <div className="text-lg font-bold font-mono text-slate-900">
                                {facility.distance_km} km
                              </div>
                              <div className="text-[11px] text-slate-500 flex items-center sm:justify-end gap-1">
                                <Clock className="w-3 h-3" />
                                <span>
                                  {facility.distance_type === 'road'
                                    ? `${facility.drive_time_mins ?? '?'} min road`
                                    : 'Straight-line'}
                                </span>
                              </div>
                            </div>
                          </div>

                          <div className="flex flex-wrap items-center gap-2.5 mt-4 pt-3 border-t border-slate-100">
                            {facility.lat != null && facility.lng != null && (
                              <a
                                href={`https://www.google.com/maps/dir/?api=1&destination=${facility.lat},${facility.lng}`}
                                target="_blank"
                                rel="noopener noreferrer"
                                onClick={(e) => e.stopPropagation()}
                                className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-teal-700 hover:bg-teal-800 text-white text-xs font-semibold rounded-lg transition-colors"
                              >
                                <Navigation className="w-3.5 h-3.5" />
                                <span>Navigate</span>
                                <ExternalLink className="w-3 h-3" />
                              </a>
                            )}
                            {facility.contact_number && (
                              <a
                                href={`tel:${facility.contact_number}`}
                                onClick={(e) => e.stopPropagation()}
                                className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-semibold rounded-lg transition-colors border border-slate-200"
                              >
                                <PhoneCall className="w-3.5 h-3.5 text-teal-700" />
                                <span>{facility.contact_number}</span>
                              </a>
                            )}
                          </div>
                        </div>
                      );
                    })
                  )}
                </div>
                );
              })()}

              {activeTab === 'ambulances' && (
                <div className="space-y-3">
                  {ambulanceError && (
                    <div className="p-4 bg-amber-50 border border-amber-200 rounded-xl text-xs text-amber-900">
                      {ambulanceError}
                    </div>
                  )}

                  {loadingAmbulances && ambulances.length === 0 ? (
                    <div className="space-y-3">
                      {[1, 2, 3].map((n) => (
                        <div key={n} className="h-24 bg-white border border-slate-200 rounded-xl animate-pulse" />
                      ))}
                    </div>
                  ) : (
                    ambulances.map((unit) => (
                      <div
                        key={unit.id}
                        className="bg-white border border-slate-200 rounded-xl p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
                      >
                        <div className="space-y-1">
                          <div className="flex items-center gap-2">
                            <h3 className="text-sm font-bold text-slate-900">{unit.provider_name}</h3>
                            <span
                              className={`px-2 py-0.5 text-[11px] font-semibold rounded ${
                                unit.service_scope === 'national_helpline'
                                  ? 'bg-red-50 text-red-700 border border-red-200'
                                  : 'bg-blue-50 text-blue-700 border border-blue-200'
                              }`}
                            >
                              {unit.service_scope === 'national_helpline' ? 'National Helpline' : 'Hospital Desk'}
                            </span>
                          </div>
                          <p className="text-xs text-slate-600">{unit.vehicle_type}</p>
                          {unit.distance_km != null && (
                            <p className="text-[11px] text-slate-500">
                              Distance: {unit.distance_km} km
                              {unit.estimated_arrival_mins ? ` (approx. ${unit.estimated_arrival_mins} min drive)` : ''}
                            </p>
                          )}
                        </div>

                        <a
                          href={`tel:${unit.contact_number}`}
                          className="inline-flex items-center justify-center gap-2 px-4 py-2.5 bg-red-600 hover:bg-red-700 text-white text-xs font-semibold rounded-xl shrink-0 transition-colors"
                        >
                          <PhoneCall className="w-3.5 h-3.5" />
                          <span>Call {unit.contact_number}</span>
                        </a>
                      </div>
                    ))
                  )}
                </div>
              )}
            </div>

            {/* Map Column */}
            <div className="lg:col-span-5 lg:sticky lg:top-6 bg-white border border-slate-200 rounded-2xl p-3 shadow-sm space-y-3">
              <div className="flex items-center justify-between px-1">
                <span className="text-xs font-semibold text-slate-700">Live Sector Map</span>
                <span className="text-[11px] text-slate-500">
                  Origin: Blue | Hospital: Red | Clinic: Green | Doctor: Indigo
                </span>
              </div>
              <EmergencyMap
                centerLat={lat}
                centerLng={lng}
                radiusKm={radiusKm}
                centerLabel={locationLabel}
                hospitals={hospitals}
                selectedFacilityId={selectedFacilityId}
                onSelectFacility={(f) => setSelectedFacilityId(f.id)}
              />
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
