import { create } from 'zustand';
import { IntakeResponse, Symptom, Vitals, MedicalReport, AssessmentResult } from '@/types/patient';

interface IntakeState {
  consultationId: string | null;
  reason: string;
  symptoms: Symptom[];
  
  // Step 1: Deep Context
  onset: string;
  triggers: string;
  associatedSymptoms: string;

  // Step 2: Medical Profile
  medicalHistory: string;
  medications: string;
  allergies: string;
  surgeries: string;
  familyHistory: string;
  lifestyle: {
    smoker: boolean;
    alcohol: boolean;
    drugAbuse: boolean;
  };
  vitals: Vitals;

  // Step 3: Reports & Environmental
  reports: MedicalReport[];
  travelHistory: string;
  pregnancyNursing: string;
  exposure: string;

  aiResult: AssessmentResult | null;
  
  // Setters
  setConsultationId: (id: string) => void;
  setReason: (reason: string) => void;
  setDeepContext: (field: 'onset' | 'triggers' | 'associatedSymptoms', value: string) => void;
  addSymptom: (symptom: Symptom) => void;
  updateSymptom: (index: number, symptom: Symptom) => void;
  removeSymptom: (index: number) => void;
  
  setMedicalProfileText: (field: 'medicalHistory' | 'medications' | 'allergies' | 'surgeries' | 'familyHistory', value: string) => void;
  setLifestyle: (lifestyle: Partial<IntakeState['lifestyle']>) => void;
  setVitals: (vitals: Partial<Vitals>) => void;
  
  addReport: (report: MedicalReport) => void;
  removeReport: (index: number) => void;
  setEnvironmental: (field: 'travelHistory' | 'pregnancyNursing' | 'exposure', value: string) => void;

  setAiResult: (result: AssessmentResult) => void;
  
  reset: () => void;
  getIntakeData: () => any;
}

const initialState = {
  consultationId: null,
  reason: '',
  symptoms: [],
  onset: '',
  triggers: '',
  associatedSymptoms: '',
  medicalHistory: '',
  medications: '',
  allergies: '',
  surgeries: '',
  familyHistory: '',
  lifestyle: { smoker: false, alcohol: false, drugAbuse: false },
  vitals: {},
  reports: [],
  travelHistory: '',
  pregnancyNursing: '',
  exposure: '',
  aiResult: null,
};

export const useIntakeStore = create<IntakeState>()(
    (set, get) => ({
      ...initialState,
      
      setConsultationId: (id) => set({ consultationId: id }),
      setReason: (reason) => set({ reason }),
      setDeepContext: (field, value) => set({ [field]: value }),
      
      addSymptom: (symptom) => set((state) => ({ symptoms: [...state.symptoms, symptom] })),
      updateSymptom: (index, symptom) => set((state) => {
        const newSymptoms = [...state.symptoms];
        newSymptoms[index] = symptom;
        return { symptoms: newSymptoms };
      }),
      removeSymptom: (index) => set((state) => {
        const newSymptoms = [...state.symptoms];
        newSymptoms.splice(index, 1);
        return { symptoms: newSymptoms };
      }),
      
      setMedicalProfileText: (field, value) => set({ [field]: value }),
      setLifestyle: (lifestyle) => set((state) => ({ lifestyle: { ...state.lifestyle, ...lifestyle } })),
      setVitals: (vitals) => set((state) => ({ vitals: { ...state.vitals, ...vitals } })),
      
      addReport: (report) => set((state) => ({ reports: [...state.reports, report] })),
      removeReport: (index) => set((state) => {
        const newReports = [...state.reports];
        newReports.splice(index, 1);
        return { reports: newReports };
      }),
      setEnvironmental: (field, value) => set({ [field]: value }),
      
      setAiResult: (result) => set({ aiResult: result }),
      
      reset: () => set(initialState),
      
      getIntakeData: () => {
        const state = get();
        return {
          reason: state.reason,
          symptoms: state.symptoms,
          onset: state.onset,
          triggers: state.triggers,
          associatedSymptoms: state.associatedSymptoms,
          medicalHistory: state.medicalHistory,
          medications: state.medications,
          allergies: state.allergies,
          surgeries: state.surgeries,
          familyHistory: state.familyHistory,
          lifestyle: state.lifestyle,
          vitals: state.vitals,
          reports: state.reports,
          travelHistory: state.travelHistory,
          pregnancyNursing: state.pregnancyNursing,
          exposure: state.exposure,
        };
      }
    })
);
