import { apiClient } from "./client";

export interface ClinicalAssessmentData {
  diagnostic_impression: string;
  clinical_observations?: string;
  treatment_plan: string;
  patient_instructions: string;
  ai_alignment: "accepted" | "modified" | "overridden" | "ignored";
  ai_override_rationale?: string;
}

export interface FollowUpPlanData {
  is_required: boolean;
  timeframe_days?: number;
  recommended_date?: string;
  reason?: string;
  instructions?: string;
}

export interface PrescriptionItemData {
  medicine_id?: string;
  medication_name: string;
  dosage: string;
  frequency: string;
  duration_days: number;
  quantity: number;
  instructions?: string;
}

export interface PrescriptionData {
  items: PrescriptionItemData[];
  notes?: string;
  validity_days?: number;
}

export const saveClinicalAssessment = async (caseId: string, data: ClinicalAssessmentData) => {
  const response = await apiClient.post(`/cases/${caseId}/assessment`, data);
  return response.data;
};

export const getClinicalAssessment = async (caseId: string) => {
  const response = await apiClient.get(`/cases/${caseId}/assessment`);
  return response.data;
};

export const saveFollowUpPlan = async (caseId: string, data: FollowUpPlanData) => {
  const response = await apiClient.post(`/cases/${caseId}/follow-up`, data);
  return response.data;
};

export const createPrescription = async (caseId: string, data: PrescriptionData) => {
  const response = await apiClient.post(`/cases/${caseId}/prescriptions`, data);
  return response.data;
};

export const getPrescriptions = async (caseId: string) => {
  const response = await apiClient.get(`/cases/${caseId}/prescriptions`);
  return response.data;
};

export const updatePrescriptionStatus = async (caseId: string, rxId: string, status: string) => {
  const response = await apiClient.patch(`/cases/${caseId}/prescriptions/${rxId}/status`, { status });
  return response.data;
};

export const completeCase = async (caseId: string, finalNotes?: string) => {
  const response = await apiClient.post(`/cases/${caseId}/complete`, { final_notes: finalNotes });
  return response.data;
};

export const getPatientOutcome = async (consultationId: string) => {
  const response = await apiClient.get(`/consultations/${consultationId}/outcome`);
  return response.data;
};