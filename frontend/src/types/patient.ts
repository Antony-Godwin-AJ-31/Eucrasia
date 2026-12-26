export type SafetyState = 'NORMAL' | 'EMERGENCY' | 'CRISIS';

export interface Symptom {
  description: string;
  severity: number; // 1-10
  duration: string;
}

export interface Vitals {
  heartRate?: number;
  bloodPressureSys?: number;
  bloodPressureDia?: number;
  temperature?: number;
  oxygenSaturation?: number;
}

export interface MedicalReport {
  id: string;
  fileName: string;
  fileUrl: string;
  type: string;
}

export interface IntakeResponse {
  reason: string;
  symptoms: Symptom[];
  medicalHistory?: string;
  medications?: string;
  vitals?: Vitals;
  reports?: MedicalReport[];
}

export interface AssessmentResult {
  id: string;
  safetyState: SafetyState;
  summary: string;
  aiAssessment: string;
  followUpQuestions: string[];
  intakeData: IntakeResponse;
  createdAt: string;
}

export interface Consultation {
  id: string;
  patientId?: string;
  status: 'DRAFT' | 'ASSESSED' | 'COMPLETED';
  intakeResponse?: IntakeResponse;
  assessment?: AssessmentResult;
  createdAt: string;
  updatedAt: string;
}