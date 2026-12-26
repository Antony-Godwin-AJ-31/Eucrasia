import { apiClient } from "./client";

export interface HealthcareFacility {
  id: string;
  name: string;
  address: string;
  distance_km: number;
  distance_type?: "road" | "straight_line";
  drive_time_mins?: number | null;
  specialties: string[];
  emergency_capable: boolean;
  rating?: number | null;
  contact_number?: string | null;
  lat?: number | null;
  lng?: number | null;
  facility_type?: "hospital" | "clinic" | "doctor" | string;
  source?: string;
}

export interface AmbulanceService {
  id: string;
  provider_name: string;
  estimated_arrival_mins?: number | null;
  is_available: boolean;
  contact_number: string;
  vehicle_type: string;
  service_scope?: "national_helpline" | "hospital_desk" | string;
  distance_km?: number | null;
}

export interface GeocodeResult {
  display_name: string;
  lat: number;
  lng: number;
}

export const getNearbyHospitals = async (
  lat: number,
  lng: number,
  specialty?: string,
  radius_km: number = 10.0,
  signal?: AbortSignal,
  facility_type?: string
) => {
  const params: Record<string, any> = { lat, lng, radius_km };
  if (specialty && specialty !== "all") params.specialty = specialty;
  if (facility_type && facility_type !== "all") params.facility_type = facility_type;
  const res = await apiClient.get<HealthcareFacility[]>("/discovery/hospitals", {
    params,
    signal,
    timeout: 15000,
  });
  return res.data;
};

export const getNearbyAmbulances = async (
  lat: number,
  lng: number,
  signal?: AbortSignal
) => {
  const res = await apiClient.get<AmbulanceService[]>("/discovery/ambulances", {
    params: { lat, lng },
    signal,
    timeout: 15000,
  });
  return res.data;
};

export const geocodeIndia = async (q: string): Promise<GeocodeResult[]> => {
  const res = await apiClient.get<GeocodeResult[]>("/discovery/geocode", {
    params: { q },
    timeout: 6000,
  });
  return res.data;
};
