export interface PractitionerInfo {
  id: string;
  name: string;
  email: string;
  role: string;
  specialty?: string;
  verification_status?: string;
  onboarding_complete?: boolean;
}