export interface Specialty {
  id: string;
  label: string;
  description: string;
  category: 'physical' | 'mental';
  keywords: string[];
  icon: string;
}

export const SPECIALTIES: Specialty[] = [
  // Physical Health
  { id: 'general-practitioner', label: 'General Practitioner', description: 'General medicine and primary care', category: 'physical', icon: 'GP', keywords: ['general', 'primary care', 'common illness', 'checkup'] },
  { id: 'internal-medicine', label: 'Internal Medicine / Physician', description: 'Adult internal medicine', category: 'physical', icon: 'IM', keywords: ['internal', 'physician', 'adult'] },
  { id: 'cardiologist', label: 'Cardiologist', description: 'Heart-related', category: 'physical', icon: 'CR', keywords: ['heart', 'cardiac', 'chest pain', 'palpitation'] },
  { id: 'pulmonologist', label: 'Pulmonologist', description: 'Lung and breathing-related', category: 'physical', icon: 'PL', keywords: ['lung', 'breathing', 'respiratory', 'asthma'] },
  { id: 'neurologist', label: 'Neurologist', description: 'Brain and nervous system', category: 'physical', icon: 'NR', keywords: ['brain', 'nerve', 'headache', 'migraine', 'seizure'] },
  { id: 'gastroenterologist', label: 'Gastroenterologist', description: 'Digestive system', category: 'physical', icon: 'GS', keywords: ['stomach', 'digestive', 'bowel', 'nausea'] },
  { id: 'endocrinologist', label: 'Endocrinologist', description: 'Hormones and metabolism', category: 'physical', icon: 'EN', keywords: ['diabetes', 'thyroid', 'hormone'] },
  { id: 'nephrologist', label: 'Nephrologist', description: 'Kidney-related', category: 'physical', icon: 'NP', keywords: ['kidney', 'renal'] },
  { id: 'dermatologist', label: 'Dermatologist', description: 'Skin-related', category: 'physical', icon: 'DR', keywords: ['skin', 'rash', 'acne', 'eczema'] },
  { id: 'oncologist', label: 'Oncologist', description: 'Cancer-related', category: 'physical', icon: 'ON', keywords: ['cancer', 'tumor', 'oncology'] },
  { id: 'orthopedic', label: 'Orthopedic Specialist', description: 'Bones and joints', category: 'physical', icon: 'OR', keywords: ['bone', 'joint', 'fracture', 'back pain'] },
  { id: 'physiotherapist', label: 'Physiotherapist', description: 'Physical rehabilitation and mobility', category: 'physical', icon: 'PT', keywords: ['rehabilitation', 'mobility', 'muscle', 'physiotherapy'] },
  { id: 'ent', label: 'ENT Specialist', description: 'Ear, nose, and throat', category: 'physical', icon: 'ET', keywords: ['ear', 'nose', 'throat', 'sinusitis'] },
  { id: 'gynecologist', label: 'Gynecologist / Obstetrician', description: "Women's reproductive health and pregnancy", category: 'physical', icon: 'GY', keywords: ['women', 'pregnancy', 'gynecological'] },
  { id: 'pediatrician', label: 'Pediatrician', description: "Children's health", category: 'physical', icon: 'PD', keywords: ['child', 'infant', 'pediatric'] },
  { id: 'ophthalmologist', label: 'Ophthalmologist', description: 'Eye-related', category: 'physical', icon: 'OP', keywords: ['eye', 'vision', 'ocular'] },
  { id: 'urologist', label: 'Urologist', description: 'Urinary and male reproductive health', category: 'physical', icon: 'UR', keywords: ['urinary', 'prostate', 'bladder'] },
  { id: 'rheumatologist', label: 'Rheumatologist', description: 'Autoimmune and joint-related', category: 'physical', icon: 'RH', keywords: ['autoimmune', 'arthritis', 'lupus', 'inflammation'] },
  // Mental Health
  { id: 'therapist', label: 'Therapist', description: 'Therapy and emotional support', category: 'mental', icon: 'TH', keywords: ['emotional', 'therapy', 'support', 'grief'] },
  { id: 'psychologist', label: 'Psychologist', description: 'Psychological assessment and therapy', category: 'mental', icon: 'PS', keywords: ['anxiety', 'depression', 'psychology', 'phobia'] },
  { id: 'psychiatrist', label: 'Psychiatrist', description: 'Mental health and psychiatric treatment', category: 'mental', icon: 'PY', keywords: ['psychiatric', 'medication', 'bipolar', 'schizophrenia'] },
  { id: 'counsellor', label: 'Counsellor', description: 'General counselling and emotional support', category: 'mental', icon: 'CN', keywords: ['counselling', 'stress', 'guidance', 'relationships'] },
];

export const PHYSICAL_SPECIALTIES = SPECIALTIES.filter(s => s.category === 'physical');
export const MENTAL_SPECIALTIES = SPECIALTIES.filter(s => s.category === 'mental');

export function recommendSpecialtyFromKeywords(aiSummaryJson: string | undefined): Specialty | null {
  if (!aiSummaryJson) return null;
  try {
    const data = JSON.parse(aiSummaryJson);
    const signals = [
      String(data.summary || ''),
      ...(data.possible_concerns || []).map(String),
      ...(data.key_findings || []).map(String),
    ].join(' ').toLowerCase();

    let bestMatch: { specialty: Specialty; score: number } | null = null;
    for (const specialty of SPECIALTIES) {
      const score = specialty.keywords.filter(kw => signals.includes(kw)).length;
      if (score > 0 && (!bestMatch || score > bestMatch.score)) {
        bestMatch = { specialty, score };
      }
    }
    return bestMatch?.specialty || null;
  } catch {
    return null;
  }
}
