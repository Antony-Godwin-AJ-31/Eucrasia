'use client';
import { apiClient } from './client';
import { searchMedicines, getMedicineDetail, checkMedicineClassification, MedicineItem } from './medicines';

export { searchMedicines, getMedicineDetail };
export type { MedicineItem as MedicineSearchResult };

export type OrderStatus =
  | 'order_created'
  | 'pharmacy_searching'
  | 'pharmacy_selected'
  | 'awaiting_pharmacy_confirmation'
  | 'pharmacy_confirmed'
  | 'delivery_partner_searching'
  | 'delivery_assigned'
  | 'partner_en_route_to_pharmacy'
  | 'arrived_at_pharmacy'
  | 'pickup_verification'
  | 'medicine_collected'
  | 'partner_en_route_to_patient'
  | 'arrived_at_patient'
  | 'delivery_verification'
  | 'delivered'
  | 'cancelled'
  | 'failed'
  | 'pending'
  | 'processing'
  | 'fulfilling'
  | 'packed'
  | 'dispatched'
  | 'unavailable';

export interface OrderItemCreate {
  medicine_id?: string;
  medication_name: string;
  dosage: string;
  quantity: number;
  unit_price?: number;
}

export interface OrderCreate {
  prescription_id: string;
  consultation_id: string;
  delivery_address: string;
  items: OrderItemCreate[];
}

export interface DeliveryEventOut {
  event_type: string;
  description?: string;
  occurred_at: string;
}

export interface OrderItemOut {
  id: string;
  medication_name: string;
  dosage: string;
  quantity: number;
  unit_price?: number;
  is_available: boolean;
}

export interface OrderOut {
  id: string;
  prescription_id?: string;
  consultation_id?: string;
  status: OrderStatus;
  delivery_address: string;
  tracking_id?: string;
  estimated_delivery?: string;
  created_at: string;
  updated_at: string;
  items: OrderItemOut[];
  events: DeliveryEventOut[];
  is_prescription_order: boolean;
  pharmacy_id?: string;
  pharmacy_name?: string;
  pharmacy_phone?: string;
  pharmacy_address?: string;
  delivery_partner_name?: string;
  delivery_partner_phone?: string;
  otp_generated_at?: string;
  pickup_verified_at?: string;
  delivery_verified_at?: string;
}

export interface PrescriptionValidationResult {
  is_valid: boolean;
  reason?: string;
  prescription_id?: string;
  practitioner_name?: string;
  items: Array<{ medicine_id?: string; medication_name: string; dosage: string; quantity: number }>;
}

export interface PatientPrescriptionOut {
  id: string;
  consultation_id: string;
  practitioner_id: string;
  practitioner_name: string;
  status: string;
  notes?: string | null;
  issued_at?: string | null;
  valid_until?: string | null;
  order?: {
    order_id: string;
    status: string;
    pharmacy_name?: string | null;
    created_at?: string | null;
  } | null;
  items: Array<{
    id: string;
    medicine_id?: string | null;
    medication_name: string;
    dosage: string;
    frequency: string;
    duration_days: number;
    quantity: number;
    instructions?: string | null;
  }>;
}

export interface PharmacyResult {
  id: string;
  name: string;
  address: string;
  distance_km: number;
  distance_type?: string;
  drive_time_mins?: number | null;
  phone: string | null;
  opening_hours: string | null;
  is_open_now: boolean | null;
  is_24_7: boolean;
  lat: number;
  lng: number;
  last_checked: string;
  verification_status: string;
  source?: string;
}

export interface DirectOrderCreate {
  delivery_address: string;
  items: OrderItemCreate[];
  pharmacy_id?: string;
  pharmacy_name?: string;
  pharmacy_address?: string;
  pharmacy_phone?: string;
  patient_lat?: number;
  patient_lng?: number;
}

export interface OTPResponse {
  otp: string;
  expires_in_minutes: number;
  message: string;
}

export const validatePrescription = async (
  prescriptionId: string
): Promise<PrescriptionValidationResult> => {
  const res = await apiClient.get<PrescriptionValidationResult>(`/pharmacy/validate/${prescriptionId}`);
  return res.data;
};

export const getMyPrescriptions = async (): Promise<PatientPrescriptionOut[]> => {
  const res = await apiClient.get<PatientPrescriptionOut[]>('/pharmacy/prescriptions/my');
  return Array.isArray(res.data) ? res.data : [];
};

export const placeOrder = async (payload: OrderCreate): Promise<OrderOut> => {
  const res = await apiClient.post<OrderOut>('/pharmacy/orders', payload);
  return res.data;
};

export const listOrders = async (): Promise<OrderOut[]> => {
  const res = await apiClient.get<OrderOut[]>('/pharmacy/orders');
  return Array.isArray(res.data) ? res.data : [];
};

export const getOrder = async (orderId: string): Promise<OrderOut> => {
  const res = await apiClient.get<OrderOut>(`/pharmacy/orders/${orderId}`);
  return res.data;
};

export const cancelOrder = async (orderId: string): Promise<OrderOut> => {
  const res = await apiClient.post<OrderOut>(`/pharmacy/orders/${orderId}/cancel`);
  return res.data;
};

export const getMedicineClassification = checkMedicineClassification;

export const searchNearbyPharmacies = async (
  lat: number,
  lng: number,
  radius_km = 15
): Promise<PharmacyResult[]> => {
  const res = await apiClient.get<PharmacyResult[]>('/discovery/pharmacies', {
    params: { lat, lng, radius_km },
  });
  return Array.isArray(res.data) ? res.data : [];
};

export const placeDirectOrder = async (payload: DirectOrderCreate): Promise<OrderOut> => {
  const res = await apiClient.post<OrderOut>('/pharmacy/direct-orders', payload);
  return res.data;
};

export const generateDeliveryOTP = async (orderId: string): Promise<OTPResponse> => {
  const res = await apiClient.post<OTPResponse>(`/pharmacy/orders/${orderId}/generate-delivery-otp`);
  return res.data;
};

export const verifyPickupOTP = async (orderId: string, otp: string): Promise<OrderOut> => {
  const res = await apiClient.post<OrderOut>(`/pharmacy/orders/${orderId}/verify-pickup`, { otp });
  return res.data;
};

export const verifyDeliveryOTP = async (orderId: string, otp: string): Promise<OrderOut> => {
  const res = await apiClient.post<OrderOut>(`/pharmacy/orders/${orderId}/verify-delivery`, { otp });
  return res.data;
};

export const updateOrderStatus = async (
  orderId: string,
  status: string,
  description?: string
): Promise<OrderOut> => {
  const res = await apiClient.patch<OrderOut>(`/pharmacy/orders/${orderId}/status`, {
    status,
    description,
  });
  return res.data;
};
