'use client';

import React, { useEffect, useState, useCallback } from 'react';
import { useParams, useSearchParams, useRouter } from 'next/navigation';
import {
  Stethoscope,
  MapPin,
  Search,
  Phone,
  Navigation,
  Crosshair,
  Clock,
  Star,
  Video,
  Building2,
} from 'lucide-react';
import { useIntakeStore } from '@/stores/intakeStore';
import { useLocationStore } from '@/stores/locationStore';
import { listPublicPractitioners, PractitionerPublicProfile } from '@/lib/api/bookings';
import {
  getNearbyHospitals,
  geocodeIndia,
  type HealthcareFacility,
  type GeocodeResult,
} from '@/lib/api/discovery';
import {
  PHYSICAL_SPECIALTIES,
  MENTAL_SPECIALTIES,
  recommendSpecialtyFromKeywords,
} from '@/lib/data/specialties';

export default function MarketplaceBrowsePage() {
  const params = useParams();
  const locale = (params?.locale as string) || 'en';
  const searchParams = useSearchParams();
  const router = useRouter();

  const urlConsultationId = searchParams?.get('consultationId');
  const storeConsultationId = useIntakeStore((state) => state.consultationId);
  const consultationId = urlConsultationId || storeConsultationId;
  const aiResult = useIntakeStore((state) => state.aiResult);

  const storedLoc = useLocationStore((s) => ({
    lat: s.lat,
    lng: s.lng,
    label: s.label,
    setLocation: s.setLocation,
  }));

  const [viewMode, setViewMode] = useState<'online' | 'nearby'>('online');

  // Online Eucrasia practitioners
  const [practitioners, setPractitioners] = useState<PractitionerPublicProfile[]>([]);
  const [loadingOnline, setLoadingOnline] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [specialty, setSpecialty] = useState('');
  const [priceLimit, setPriceLimit] = useState<number | null>(null);
  const [language, setLanguage] = useState('');
  const [status, setStatus] = useState('all');
  const [aiRecommendation, setAiRecommendation] = useState<string | null>(null);

  // Nearby physical clinics & doctors
  const [lat, setLat] = useState<number>(storedLoc.lat ?? 13.0827);
  const [lng, setLng] = useState<number>(storedLoc.lng ?? 80.2707);
  const [locationLabel, setLocationLabel] = useState<string>(storedLoc.label || 'Chennai');
  const [radiusKm, setRadiusKm] = useState<number>(10);
  const [nearbyClinics, setNearbyClinics] = useState<HealthcareFacility[]>([]);
  const [loadingNearby, setLoadingNearby] = useState(false);
  const [placeQuery, setPlaceQuery] = useState('');
  const [placeResults, setPlaceResults] = useState<GeocodeResult[]>([]);
  const [clinicNameQuery, setClinicNameQuery] = useState('');

  useEffect(() => {
    if (aiResult?.aiAssessment) {
      const rec = recommendSpecialtyFromKeywords(aiResult.aiAssessment);
      if (rec) {
        setAiRecommendation(rec.label);
        setSpecialty(rec.id);
      }
    }
  }, [aiResult]);

  const fetchPractitioners = useCallback(async () => {
    try {
      const queryParams: Record<string, any> = {};
      if (specialty) queryParams.specialty = specialty;
      if (priceLimit !== null) queryParams.max_fee = priceLimit;
      if (language) queryParams.language = language;
      const data = await listPublicPractitioners(queryParams);
      let filtered = data;
      if (searchQuery) {
        const q = searchQuery.toLowerCase();
        filtered = filtered.filter(
          (p) =>
            p.full_name.toLowerCase().includes(q) ||
            (p.specialty && p.specialty.toLowerCase().includes(q))
        );
      }
      if (status === 'online') {
        filtered = filtered.filter((p) => p.online_status === 'online');
      }
      setPractitioners(filtered);
    } catch (err) {
      console.error('Failed to fetch practitioners', err);
    } finally {
      setLoadingOnline(false);
    }
  }, [specialty, priceLimit, language, searchQuery, status]);

  useEffect(() => {
    setLoadingOnline(true);
    void fetchPractitioners();
  }, [fetchPractitioners]);

  const detectGps = useCallback(() => {
    if (typeof window === 'undefined' || !navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLat(pos.coords.latitude);
        setLng(pos.coords.longitude);
        setLocationLabel(
          `Current GPS (${pos.coords.latitude.toFixed(4)}, ${pos.coords.longitude.toFixed(4)})`
        );
        storedLoc.setLocation(pos.coords.latitude, pos.coords.longitude, {
          label: 'Device GPS',
          source: 'gps',
        });
      },
      () => {},
      { timeout: 6000 }
    );
  }, []);

  const fetchNearbyClinics = useCallback(async () => {
    setLoadingNearby(true);
    try {
      const data = await getNearbyHospitals(
        lat,
        lng,
        undefined,
        radiusKm,
        undefined,
        'clinic_and_doctor'
      );
      setNearbyClinics(data);
    } catch (err) {
      console.error('Failed to load nearby clinics & doctors', err);
    } finally {
      setLoadingNearby(false);
    }
  }, [lat, lng, radiusKm]);

  useEffect(() => {
    if (viewMode === 'nearby') {
      void fetchNearbyClinics();
    }
  }, [viewMode, fetchNearbyClinics]);

  const handlePlaceSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (placeQuery.trim().length < 2) return;
    try {
      setPlaceResults(await geocodeIndia(placeQuery.trim()));
    } catch {
      setPlaceResults([]);
    }
  };

  const handleBook = (pId: string) => {
    let url = `/${locale}/virtual-consultation/book/${pId}`;
    if (consultationId) url += `?consultationId=${consultationId}`;
    router.push(url);
  };

  const visibleClinics = clinicNameQuery.trim()
    ? nearbyClinics.filter(
        (c) =>
          c.name.toLowerCase().includes(clinicNameQuery.trim().toLowerCase()) ||
          c.address.toLowerCase().includes(clinicNameQuery.trim().toLowerCase())
      )
    : nearbyClinics;

  return (
    <div className="min-h-screen bg-[#FAF8F5] text-slate-900 pb-24">
      <div className="max-w-7xl mx-auto px-4 md:px-8 py-8 space-y-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-[#E5E0D5] pb-5">
          <div>
            <h1 className="text-3xl font-bold text-slate-900">Find Doctors, Clinics &amp; Practitioners</h1>
            <p className="text-sm text-slate-600 mt-1">
              Book online clinicians on Eucrasia or discover nearby local clinics and practicing doctors in your area.
            </p>
          </div>

          <div className="bg-[#F2EFE9] p-1 rounded-xl border border-[#E5E0D5] inline-flex gap-1 shrink-0">
            <button
              type="button"
              onClick={() => setViewMode('online')}
              className={`px-4 py-2 rounded-lg text-xs font-semibold inline-flex items-center gap-1.5 ${
                viewMode === 'online'
                  ? 'bg-[#0F4C3A] text-white shadow-xs'
                  : 'text-slate-700 hover:text-slate-900'
              }`}
            >
              <Video className="w-3.5 h-3.5" /> Online Practitioners ({practitioners.length})
            </button>
            <button
              type="button"
              onClick={() => setViewMode('nearby')}
              className={`px-4 py-2 rounded-lg text-xs font-semibold inline-flex items-center gap-1.5 ${
                viewMode === 'nearby'
                  ? 'bg-[#0F4C3A] text-white shadow-xs'
                  : 'text-slate-700 hover:text-slate-900'
              }`}
            >
              <Building2 className="w-3.5 h-3.5" /> Nearby Clinics &amp; Doctors
            </button>
          </div>
        </div>

        {aiRecommendation && viewMode === 'online' && (
          <div className="bg-emerald-50 border border-emerald-200 text-emerald-900 p-4 rounded-xl flex items-center justify-between text-sm">
            <p>
              Based on your assessment summary, recommended specialty:{' '}
              <strong>{aiRecommendation}</strong>
            </p>
            <button
              type="button"
              onClick={() => {
                setAiRecommendation(null);
                setSpecialty('');
              }}
              className="text-xs font-semibold text-emerald-800 hover:underline"
            >
              Clear
            </button>
          </div>
        )}

        {viewMode === 'online' ? (
          <>
            <div className="bg-white border border-[#E5E0D5] rounded-2xl p-4 shadow-xs space-y-3">
              <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                <div className="relative">
                  <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    type="text"
                    placeholder="Search clinician name or specialty..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="w-full pl-9 pr-3 py-2 text-sm bg-[#FAF8F5] border border-[#D4CEC1] rounded-lg focus:border-[#0F4C3A] focus:outline-none"
                  />
                </div>
                <select
                  value={specialty}
                  onChange={(e) => setSpecialty(e.target.value)}
                  className="px-3 py-2 text-sm bg-[#FAF8F5] border border-[#D4CEC1] rounded-lg"
                >
                  <option value="">All Specialties</option>
                  <optgroup label="Physical Health">
                    {PHYSICAL_SPECIALTIES.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.label}
                      </option>
                    ))}
                  </optgroup>
                  <optgroup label="Mental Health">
                    {MENTAL_SPECIALTIES.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.label}
                      </option>
                    ))}
                  </optgroup>
                </select>
                <select
                  value={language}
                  onChange={(e) => setLanguage(e.target.value)}
                  className="px-3 py-2 text-sm bg-[#FAF8F5] border border-[#D4CEC1] rounded-lg"
                >
                  <option value="">All Languages</option>
                  <option value="English">English</option>
                  <option value="Tamil">Tamil</option>
                  <option value="Hindi">Hindi</option>
                  <option value="Telugu">Telugu</option>
                  <option value="Malayalam">Malayalam</option>
                  <option value="Kannada">Kannada</option>
                </select>
                <select
                  value={status}
                  onChange={(e) => setStatus(e.target.value)}
                  className="px-3 py-2 text-sm bg-[#FAF8F5] border border-[#D4CEC1] rounded-lg"
                >
                  <option value="all">All Availability</option>
                  <option value="online">Online Now</option>
                </select>
              </div>
              <div className="flex flex-wrap gap-2 text-xs">
                {[
                  { val: null, label: 'Any Fee' },
                  { val: 0, label: 'Free' },
                  { val: 500, label: 'Under Rs. 500' },
                  { val: 1000, label: 'Under Rs. 1000' },
                ].map((opt) => (
                  <button
                    key={String(opt.val)}
                    type="button"
                    onClick={() => setPriceLimit(opt.val)}
                    className={`px-3 py-1.5 rounded-lg border font-semibold ${
                      priceLimit === opt.val
                        ? 'bg-[#0F4C3A] text-white border-[#0F4C3A]'
                        : 'bg-[#FAF8F5] text-slate-700 border-[#E5E0D5]'
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            {loadingOnline ? (
              <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
                {[1, 2, 3].map((i) => (
                  <div key={i} className="h-56 bg-white border border-[#E5E0D5] rounded-2xl animate-pulse" />
                ))}
              </div>
            ) : practitioners.length === 0 ? (
              <div className="bg-white border border-[#E5E0D5] rounded-2xl p-12 text-center space-y-3">
                <Stethoscope className="w-10 h-10 text-slate-300 mx-auto" />
                <p className="text-base font-bold text-slate-900">No online clinicians matched your filter</p>
                <button
                  type="button"
                  onClick={() => setViewMode('nearby')}
                  className="px-4 py-2 bg-[#0F4C3A] text-white text-xs font-semibold rounded-lg"
                >
                  Browse Nearby Clinics &amp; Doctors Near You
                </button>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                {practitioners.map((p) => (
                  <div
                    key={p.id}
                    className="bg-white border border-[#E5E0D5] rounded-2xl p-5 flex flex-col justify-between gap-4 shadow-xs hover:border-[#0F4C3A]/50 transition-all"
                  >
                    <div className="space-y-3">
                      <div className="flex items-start justify-between gap-3">
                        <div className="flex items-center gap-3">
                          <div className="w-11 h-11 rounded-full bg-[#0F4C3A]/10 text-[#0F4C3A] border border-[#0F4C3A]/20 flex items-center justify-center font-bold text-base">
                            {p.full_name.charAt(0)}
                          </div>
                          <div>
                            <h3 className="font-bold text-slate-900">{p.full_name}</h3>
                            <p className="text-xs text-slate-600">{p.specialty || 'General Physician'}</p>
                          </div>
                        </div>
                        <span
                          className={`px-2 py-0.5 rounded-full text-[11px] font-semibold border ${
                            p.online_status === 'online'
                              ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                              : 'bg-slate-100 text-slate-600 border-slate-200'
                          }`}
                        >
                          {p.online_status === 'online' ? 'Online' : 'Schedule'}
                        </span>
                      </div>

                      <div className="grid grid-cols-2 gap-2 text-xs bg-[#FAF8F5] border border-[#E5E0D5] p-3 rounded-xl">
                        <div>
                          <span className="text-slate-500 block">Consultation Fee</span>
                          <span className="font-bold text-slate-900">
                            {p.consultation_fee === 0 ? 'Free' : `Rs. ${p.consultation_fee}`}
                          </span>
                        </div>
                        <div>
                          <span className="text-slate-500 block">Rating</span>
                          <span className="font-bold text-slate-900 inline-flex items-center gap-1">
                            <Star className="w-3 h-3 text-amber-600" /> {p.avg_rating.toFixed(1)} ({p.total_reviews})
                          </span>
                        </div>
                      </div>
                    </div>

                    <button
                      type="button"
                      onClick={() => handleBook(p.id)}
                      className="w-full py-2.5 bg-[#0F4C3A] hover:bg-[#0B3B2D] text-white font-semibold rounded-xl text-xs"
                    >
                      Book Consultation
                    </button>
                  </div>
                ))}
              </div>
            )}
          </>
        ) : (
          <div className="space-y-5">
            <div className="bg-white border border-[#E5E0D5] rounded-2xl p-5 shadow-xs space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <p className="text-xs text-slate-600">
                  Searching near <span className="font-bold text-slate-900">{locationLabel}</span> |{' '}
                  <span className="font-bold text-[#0F4C3A]">{visibleClinics.length}</span> clinics &amp; doctors within {radiusKm} km
                </p>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={detectGps}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-[#0F4C3A] text-white text-xs font-semibold rounded-lg"
                  >
                    <Crosshair className="w-3.5 h-3.5" /> Use My GPS
                  </button>
                  <select
                    value={radiusKm}
                    onChange={(e) => setRadiusKm(Number(e.target.value))}
                    className="px-2.5 py-1.5 text-xs bg-[#FAF8F5] border border-[#D4CEC1] rounded-lg"
                  >
                    <option value={5}>5 km</option>
                    <option value={10}>10 km</option>
                    <option value={15}>15 km</option>
                    <option value={25}>25 km</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <form onSubmit={handlePlaceSearch} className="relative flex gap-2">
                  <input
                    type="text"
                    value={placeQuery}
                    onChange={(e) => setPlaceQuery(e.target.value)}
                    placeholder="Change area (city, locality, or PIN code)..."
                    className="flex-1 px-3 py-2 text-xs bg-[#FAF8F5] border border-[#D4CEC1] rounded-lg focus:border-[#0F4C3A] focus:outline-none"
                  />
                  <button
                    type="submit"
                    className="px-3.5 py-2 bg-slate-900 text-white text-xs font-semibold rounded-lg"
                  >
                    Set Area
                  </button>
                  {placeResults.length > 0 && (
                    <div className="absolute left-0 right-0 top-10 bg-white border border-[#E5E0D5] rounded-xl shadow-lg divide-y z-20 max-h-48 overflow-y-auto">
                      {placeResults.map((r, i) => (
                        <button
                          key={i}
                          type="button"
                          onClick={() => {
                            setLat(r.lat);
                            setLng(r.lng);
                            setLocationLabel(r.display_name.split(',').slice(0, 2).join(', '));
                            setPlaceResults([]);
                          }}
                          className="w-full text-left px-3 py-2 text-xs hover:bg-[#FAF8F5]"
                        >
                          {r.display_name}
                        </button>
                      ))}
                    </div>
                  )}
                </form>
                <input
                  type="text"
                  value={clinicNameQuery}
                  onChange={(e) => setClinicNameQuery(e.target.value)}
                  placeholder="Filter clinics or doctors by name..."
                  className="px-3 py-2 text-xs bg-[#FAF8F5] border border-[#D4CEC1] rounded-lg focus:border-[#0F4C3A] focus:outline-none"
                />
              </div>
            </div>

            {loadingNearby ? (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {[1, 2, 3, 4].map((i) => (
                  <div key={i} className="h-36 bg-white border border-[#E5E0D5] rounded-2xl animate-pulse" />
                ))}
              </div>
            ) : visibleClinics.length === 0 ? (
              <div className="bg-white border border-[#E5E0D5] rounded-2xl p-10 text-center text-sm text-slate-600">
                No local clinics or doctors found within {radiusKm} km. Try expanding your radius.
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {visibleClinics.map((c) => (
                  <div
                    key={c.id}
                    className="bg-white border border-[#E5E0D5] rounded-2xl p-5 flex flex-col justify-between gap-4 shadow-xs"
                  >
                    <div className="space-y-2">
                      <div className="flex justify-between items-start gap-2">
                        <div>
                          <div className="flex flex-wrap items-center gap-2">
                            <h3 className="font-bold text-slate-900 text-base">{c.name}</h3>
                            <span
                              className={`px-2 py-0.5 text-[11px] font-semibold rounded-full border ${
                                c.facility_type === 'doctor'
                                  ? 'bg-blue-50 text-blue-800 border-blue-200'
                                  : 'bg-emerald-50 text-emerald-900 border-emerald-200'
                              }`}
                            >
                              {c.facility_type === 'doctor' ? 'Doctor' : 'Clinic'}
                            </span>
                          </div>
                          <p className="text-xs text-slate-600 mt-1 flex items-start gap-1">
                            <MapPin className="w-3.5 h-3.5 text-slate-400 shrink-0 mt-0.5" />
                            <span>{c.address}</span>
                          </p>
                        </div>
                        <div className="text-right shrink-0">
                          <span className="text-xs font-bold font-mono text-[#0F4C3A]">
                            {c.distance_km} km
                          </span>
                          {c.drive_time_mins && (
                            <span className="block text-[11px] text-slate-500 inline-flex items-center gap-1">
                              <Clock className="w-3 h-3" /> {c.drive_time_mins} min
                            </span>
                          )}
                        </div>
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {c.specialties.slice(0, 3).map((s) => (
                          <span
                            key={s}
                            className="px-2 py-0.5 bg-[#F2EFE9] text-slate-700 text-[11px] font-medium rounded"
                          >
                            {s}
                          </span>
                        ))}
                      </div>
                    </div>

                    <div className="flex gap-2 pt-3 border-t border-[#F2EFE9]">
                      {c.contact_number && (
                        <a
                          href={`tel:${c.contact_number}`}
                          className="px-3 py-2 bg-white border border-[#D4CEC1] rounded-xl text-xs font-semibold text-slate-800 inline-flex items-center gap-1"
                        >
                          <Phone className="w-3.5 h-3.5" /> Call
                        </a>
                      )}
                      {c.lat != null && c.lng != null && (
                        <a
                          href={`https://www.google.com/maps/dir/?api=1&destination=${c.lat},${c.lng}`}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="flex-1 px-4 py-2 bg-[#0F4C3A] hover:bg-[#0B3B2D] text-white rounded-xl text-xs font-semibold inline-flex items-center justify-center gap-1.5"
                        >
                          <Navigation className="w-3.5 h-3.5" /> Directions
                        </a>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
