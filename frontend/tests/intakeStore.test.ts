import { describe, it, expect, beforeEach } from 'vitest';
import { useIntakeStore } from '../src/stores/intakeStore';

describe('intakeStore', () => {
  beforeEach(() => {
    useIntakeStore.getState().reset();
  });

  it('should initialize with default state', () => {
    const state = useIntakeStore.getState();
    expect(state.reason).toBe('');
    expect(state.symptoms).toEqual([]);
    expect(state.medicalHistory).toBe('');
    expect(state.vitals).toEqual({});
  });

  it('should update reason', () => {
    useIntakeStore.getState().setReason('Headache');
    expect(useIntakeStore.getState().reason).toBe('Headache');
  });

  it('should add a symptom', () => {
    const symptom = { description: 'Fever', severity: 7, duration: '2 days' };
    useIntakeStore.getState().addSymptom(symptom);
    expect(useIntakeStore.getState().symptoms).toHaveLength(1);
    expect(useIntakeStore.getState().symptoms[0]).toEqual(symptom);
  });

  it('should update and remove symptoms', () => {
    const symptom1 = { description: 'Fever', severity: 7, duration: '2 days' };
    const symptom2 = { description: 'Cough', severity: 4, duration: '1 week' };
    
    useIntakeStore.getState().addSymptom(symptom1);
    useIntakeStore.getState().addSymptom(symptom2);
    
    expect(useIntakeStore.getState().symptoms).toHaveLength(2);
    
    // Update
    useIntakeStore.getState().updateSymptom(0, { ...symptom1, severity: 8 });
    expect(useIntakeStore.getState().symptoms[0].severity).toBe(8);
    
    // Remove
    useIntakeStore.getState().removeSymptom(0);
    expect(useIntakeStore.getState().symptoms).toHaveLength(1);
    expect(useIntakeStore.getState().symptoms[0].description).toBe('Cough');
  });

  it('should set vitals', () => {
    useIntakeStore.getState().setVitals({ heartRate: 85, temperature: 37.5 });
    expect(useIntakeStore.getState().vitals).toEqual({ heartRate: 85, temperature: 37.5 });
    
    // Partial update
    useIntakeStore.getState().setVitals({ heartRate: 90 });
    expect(useIntakeStore.getState().vitals).toEqual({ heartRate: 90, temperature: 37.5 });
  });

  it('should return complete intake data', () => {
    const store = useIntakeStore.getState();
    store.setReason('Checkup');
    store.addSymptom({ description: 'None', severity: 1, duration: 'N/A' });
    
    const data = store.getIntakeData();
    expect(data.reason).toBe('Checkup');
    expect(data.symptoms).toHaveLength(1);
  });
});
