import { apiClient } from './client';

export interface MedicineItem {
  id: string;
  brand_name: string;
  generic_name: string;
  active_ingredients: string;
  strength: string;
  dosage_form: string;
  manufacturer?: string | null;
  regulatory_classification: string;
  schedule_category: string;
  requires_prescription: boolean;
  is_restricted: boolean;
  therapeutic_category: string;
  subcategory?: string | null;
  composition?: string | null;
  pack_size?: string | null;
  mrp_inr?: number | null;
  indications?: string | null;
  is_heavy_medication: boolean;
  status: string;
}

export interface MedicineCatalogPage {
  items: MedicineItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface MedicineCategorySummary {
  category: string;
  total: number;
  otc_count: number;
  rx_count: number;
  heavy_count: number;
}

export const searchMedicines = async (q: string, limit = 15): Promise<MedicineItem[]> => {
  if (!q || q.trim().length < 2) return [];
  const { data } = await apiClient.get<MedicineItem[]>('/medicines/search', {
    params: { q: q.trim(), limit },
  });
  return Array.isArray(data) ? data : [];
};

export const browseMedicines = async (params: {
  q?: string;
  category?: string;
  prescription_type?: string;
  dosage_form?: string;
  page?: number;
  page_size?: number;
}): Promise<MedicineCatalogPage> => {
  const { data } = await apiClient.get<MedicineCatalogPage>('/medicines', { params });
  return data;
};

export const getMedicineCategories = async (): Promise<MedicineCategorySummary[]> => {
  const { data } = await apiClient.get<MedicineCategorySummary[]>('/medicines/categories');
  return Array.isArray(data) ? data : [];
};

export const getMedicineDetail = async (id: string): Promise<MedicineItem> => {
  const { data } = await apiClient.get<MedicineItem>(`/medicines/${id}`);
  return data;
};

export const checkMedicineClassification = async (id: string) => {
  const { data } = await apiClient.get(`/medicines/${id}/classification`);
  return data;
};
