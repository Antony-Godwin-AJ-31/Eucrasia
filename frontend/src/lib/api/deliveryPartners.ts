import { apiClient } from './client';
import { verifyPickupOTP, verifyDeliveryOTP, updateOrderStatus, getOrder, OrderOut } from './pharmacy';

export { verifyPickupOTP, verifyDeliveryOTP, updateOrderStatus, getOrder };
export type { OrderOut };

export interface DeliveryPartnerOut {
  id: string;
  full_name: string;
  phone: string;
  email?: string | null;
  status: string;
  current_workload: number;
  max_concurrent_deliveries: number;
  service_radius_km: number;
  current_lat?: number | null;
  current_lng?: number | null;
  access_token?: string | null;
}

export interface DeliveryAssignment {
  order_id: string;
  status: string;
  pharmacy_name?: string | null;
  pharmacy_address?: string | null;
  pharmacy_phone?: string | null;
  delivery_address: string;
  items_count: number;
  created_at?: string | null;
}

export interface PartnerOrderDetail {
  id: string;
  status: string;
  is_prescription_order: boolean;
  pharmacy_name?: string | null;
  pharmacy_address?: string | null;
  pharmacy_phone?: string | null;
  pharmacy_lat?: number | null;
  pharmacy_lng?: number | null;
  delivery_address: string;
  items_count: number;
  items: Array<{
    id: string;
    medication_name: string;
    dosage: string;
    quantity: number;
    is_available: boolean;
  }>;
  events: Array<{
    event_type: string;
    description?: string | null;
    occurred_at: string;
  }>;
  otp_generated_at?: string | null;
  pickup_verified_at?: string | null;
  delivery_verified_at?: string | null;
  estimated_delivery?: string | null;
  created_at?: string | null;
  dev_pickup_otp_hint?: string | null;
}

export interface PartnerHistoryResponse {
  completed_count: number;
  active_count: number;
  total_items_delivered: number;
  estimated_earnings_inr: number;
  orders: DeliveryAssignment[];
}

const persistPartnerAuth = (dp: DeliveryPartnerOut) => {
  if (typeof window !== 'undefined') {
    localStorage.setItem('dp_id', dp.id);
    if (dp.access_token) {
      localStorage.setItem('partner_access_token', dp.access_token);
    }
  }
};

export const loginDeliveryPartner = async (
  phone: string,
  password: string
): Promise<DeliveryPartnerOut> => {
  const res = await apiClient.post<DeliveryPartnerOut>('/delivery-partners/login', { phone, password });
  persistPartnerAuth(res.data);
  return res.data;
};

export const registerDeliveryPartner = async (data: any): Promise<DeliveryPartnerOut> => {
  const res = await apiClient.post<DeliveryPartnerOut>('/delivery-partners/register', data);
  persistPartnerAuth(res.data);
  return res.data;
};

export const getMyPartnerProfile = async (): Promise<DeliveryPartnerOut> => {
  const res = await apiClient.get<DeliveryPartnerOut>('/delivery-partners/me');
  return res.data;
};

export const getDeliveryAssignments = async (partnerId: string): Promise<DeliveryAssignment[]> => {
  const res = await apiClient.get<DeliveryAssignment[]>(`/delivery-partners/${partnerId}/assignments`);
  return Array.isArray(res.data) ? res.data : [];
};

export const getPartnerOrder = async (
  partnerId: string,
  orderId: string
): Promise<PartnerOrderDetail> => {
  const res = await apiClient.get<PartnerOrderDetail>(
    `/delivery-partners/${partnerId}/orders/${orderId}`
  );
  return res.data;
};

export const updatePartnerStatus = async (
  partnerId: string,
  status: string,
  current_lat?: number,
  current_lng?: number
): Promise<DeliveryPartnerOut> => {
  const res = await apiClient.patch<DeliveryPartnerOut>(`/delivery-partners/${partnerId}/status`, {
    status,
    current_lat,
    current_lng,
  });
  return res.data;
};

export const updatePartnerLocation = async (
  partnerId: string,
  lat: number,
  lng: number,
  orderId?: string
): Promise<void> => {
  await apiClient.patch(`/delivery-partners/${partnerId}/location`, {
    lat,
    lng,
    order_id: orderId,
  });
};

export const handleAssignment = async (
  partnerId: string,
  orderId: string,
  action: 'accept' | 'reject'
): Promise<any> => {
  const res = await apiClient.patch(`/delivery-partners/${partnerId}/assignments/${orderId}`, {
    action,
  });
  return res.data;
};

export const createSampleOrder = async (partnerId: string): Promise<DeliveryAssignment> => {
  const res = await apiClient.post<DeliveryAssignment>(`/delivery-partners/${partnerId}/sample-order`);
  return res.data;
};

export const getAvailableOrders = async (partnerId: string): Promise<DeliveryAssignment[]> => {
  const res = await apiClient.get<DeliveryAssignment[]>(`/delivery-partners/${partnerId}/available-orders`);
  return Array.isArray(res.data) ? res.data : [];
};

export const claimAvailableOrder = async (
  partnerId: string,
  orderId: string
): Promise<DeliveryAssignment> => {
  const res = await apiClient.post<DeliveryAssignment>(
    `/delivery-partners/${partnerId}/claim/${orderId}`
  );
  return res.data;
};

export const getPartnerHistory = async (partnerId: string): Promise<PartnerHistoryResponse> => {
  const res = await apiClient.get<PartnerHistoryResponse>(`/delivery-partners/${partnerId}/history`);
  return res.data;
};

export const requestPickupOTP = async (
  orderId: string
): Promise<{ message: string; expires_in_minutes: number; pickup_otp_hint?: string | null }> => {
  const res = await apiClient.post(`/pharmacy/orders/${orderId}/request-pickup-otp`);
  return res.data;
};

export const notifyPatientArrival = async (partnerId: string, orderId: string): Promise<void> => {
  await apiClient.post(`/delivery-partners/${partnerId}/orders/${orderId}/notify-arrival`);
};
