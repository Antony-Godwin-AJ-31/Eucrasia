import { apiClient } from './client';

export interface PractitionerPublicProfile {
  id: string;
  full_name: string;
  specialty: string | null;
  bio: string | null;
  gender: string | null;
  languages: string | null;
  consultation_fee: number;
  consultation_modes: string | null;
  online_status: string; // 'online' | 'busy' | 'offline'
  avg_rating: number;
  total_reviews: number;
  total_consultations: number;
  estimated_wait_minutes: number;
  profile_picture_url: string | null;
  available_days: string | null;
  available_time_windows: string | null;
}

export interface BookingCreate {
  practitioner_id: string;
  consultation_id?: string;
  patient_name: string;
  patient_phone?: string;
  patient_email?: string;
  consultation_mode: string;
  scheduled_time?: string;
  assessment_summary?: string;
}

export interface BookingResponse {
  id: string;
  consultation_id: string | null;
  patient_session_id: string;
  practitioner_id: string;
  practitioner_name: string | null;
  patient_name: string | null;
  patient_phone: string | null;
  patient_email: string | null;
  consultation_mode: string;
  scheduled_time: string | null;
  meeting_link: string;
  assessment_summary: string | null;
  status: string;
  practitioner_notes: string | null;
  prescription_summary: string | null;
  created_at: string;
  updated_at: string;
}

export interface ReviewCreate {
  booking_id: string;
  rating: number;
  comment?: string;
}

export interface ReviewResponse {
  id: string;
  booking_id: string;
  patient_session_id: string;
  practitioner_id: string;
  rating: number;
  comment: string | null;
  created_at: string;
}

export const listPublicPractitioners = async (params?: Record<string, any>): Promise<PractitionerPublicProfile[]> => {
  const { data } = await apiClient.get('/practitioners/public', { params });
  return data;
};

export const createBooking = async (bookingData: BookingCreate): Promise<BookingResponse> => {
  const { data } = await apiClient.post('/bookings/', bookingData);
  return data;
};

export const getBooking = async (id: string): Promise<BookingResponse> => {
  const { data } = await apiClient.get(`/bookings/${id}`);
  return data;
};

export const getPractitionerBooking = async (id: string): Promise<BookingResponse> => {
  const { data } = await apiClient.get(`/bookings/practitioner/my-bookings/${id}`);
  return data;
};

export const cancelBooking = async (id: string): Promise<any> => {
  const { data } = await apiClient.delete(`/bookings/${id}`);
  return data;
};

export const updateBookingStatus = async (id: string, status: string): Promise<BookingResponse> => {
  const { data } = await apiClient.patch(`/bookings/${id}/status`, { status });
  return data;
};

export const addPrescription = async (id: string, prescription_summary: string): Promise<BookingResponse> => {
  const { data } = await apiClient.patch(`/bookings/${id}/prescription`, { prescription_summary });
  return data;
};

export const getMyBookings = async (): Promise<BookingResponse[]> => {
  const { data } = await apiClient.get('/bookings/practitioner/my-bookings');
  return data;
};

export const submitReview = async (reviewData: ReviewCreate): Promise<ReviewResponse> => {
  const { data } = await apiClient.post('/reviews/', reviewData);
  return data;
};

export const getPractitionerReviews = async (practitionerId: string): Promise<ReviewResponse[]> => {
  const { data } = await apiClient.get(`/reviews/practitioner/${practitionerId}`);
  return data;
};

export const updateOnlineStatus = async (status: string): Promise<any> => {
  const { data } = await apiClient.patch('/practitioners/me/status', { online_status: status });
  return data;
};
