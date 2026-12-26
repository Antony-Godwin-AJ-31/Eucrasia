import { apiClient } from './client';
import { Consultation, AssessmentResult } from '@/types/patient';

export const createConsultation = async (): Promise<Consultation> => {
  const response = await apiClient.post<Consultation>('/consultations/');
  return response.data;
};

export const saveIntake = async (consultationId: string, intakeData: any): Promise<void> => {
  await apiClient.post(`/consultations/${consultationId}/intake`, {
    responses: {
      reason: intakeData.reason || '',
      onset: intakeData.onset || '',
      triggers: intakeData.triggers || '',
      associatedSymptoms: intakeData.associatedSymptoms || '',
      associated_symptoms: intakeData.associatedSymptoms || '',
      medicalHistory: intakeData.medicalHistory || '',
      medical_history: intakeData.medicalHistory || '',
      medications: intakeData.medications || '',
      allergies: intakeData.allergies || '',
      surgeries: intakeData.surgeries || '',
      familyHistory: intakeData.familyHistory || '',
      family_history: intakeData.familyHistory || '',
      lifestyle: intakeData.lifestyle || { smoker: false, alcohol: false, drugAbuse: false },
      travelHistory: intakeData.travelHistory || '',
      travel_history: intakeData.travelHistory || '',
      pregnancyNursing: intakeData.pregnancyNursing || '',
      pregnancy_nursing: intakeData.pregnancyNursing || '',
      exposure: intakeData.exposure || '',
    },
  });
};

export const setReviewPreference = async (
  consultationId: string,
  shareWithPractitioner: boolean
): Promise<{ consultation_id: string; share_with_practitioner: boolean; practitioner_decision_at: string | null }> => {
  const response = await apiClient.patch(`/consultations/${consultationId}/review-preference`, {
    share_with_practitioner: shareWithPractitioner,
  });
  return response.data;
};

export const triggerAssessment = async (
  consultationId: string,
  followUpAnswers?: Record<string, string>
): Promise<AssessmentResult> => {
  const payload = followUpAnswers ? { follow_up_answers: followUpAnswers } : {};
  const response = await apiClient.post<any>(`/consultations/${consultationId}/assess`, payload, {
    timeout: 60000,
  });
  const data = response.data;
  return {
    ...data,
    safetyState: data.safety_state || data.safetyState || 'NORMAL',
    id: consultationId,
    summary: data.ai_response?.summary || '',
    aiAssessment: JSON.stringify(data.ai_response || {}),
    followUpQuestions: data.ai_response?.follow_up_questions || [],
    intakeData: data.intake_data || {},
    createdAt: new Date().toISOString(),
  } as AssessmentResult;
};

export const getConsultation = async (consultationId: string): Promise<Consultation> => {
  const response = await apiClient.get<Consultation>(`/consultations/${consultationId}`);
  return response.data;
};

export const getConsultationDetails = async (consultationId: string): Promise<any> => {
  const response = await apiClient.get(`/consultations/${consultationId}/export`);
  return response.data;
};

export const exportData = async (consultationId: string): Promise<Blob> => {
  const response = await apiClient.get(`/consultations/${consultationId}/export`, {
    responseType: 'blob',
  });
  return response.data;
};

export const saveSymptom = async (
  consultationId: string,
  symptom: { name: string; severity: number; duration_days?: number; notes?: string }
): Promise<void> => {
  await apiClient.post(`/consultations/${consultationId}/symptoms`, symptom);
};

export const saveVitals = async (
  consultationId: string,
  vitals: { heart_rate?: number; temperature?: number; blood_pressure_systolic?: number; blood_pressure_diastolic?: number }
): Promise<void> => {
  await apiClient.post(`/consultations/${consultationId}/vitals`, vitals);
};

export const uploadReport = async (consultationId: string, file: File): Promise<void> => {
  const formData = new FormData();
  formData.append('file', file);
  await apiClient.post(`/consultations/${consultationId}/reports`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
};

export const deleteConsultation = async (consultationId: string): Promise<void> => {
  await apiClient.delete(`/consultations/${consultationId}`);
};
