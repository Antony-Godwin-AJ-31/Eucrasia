import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import EmergencyScreen from '../src/components/modules/EmergencyScreen';

// Mock next-intl
vi.mock('next-intl', () => ({
  useTranslations: () => (key: string) => {
    const translations: Record<string, string> = {
      'crisis_title': 'CRISIS ALERT',
      'crisis_desc': 'Immediate emergency medical attention is required.',
      'emergency_title': 'EMERGENCY ALERT',
      'emergency_desc': 'Please seek medical attention immediately.',
      'return_home': 'Return Home',
      'immediate_action': 'Take Immediate Action',
      'emergency_number': '112 / 911',
      'do_not_wait': 'Do not wait.'
    };
    return translations[key] || key;
  }
}));

// Mock next/navigation with all hooks used by EmergencyScreen
const mockPush = vi.fn();
vi.mock('next/navigation', () => ({
  useRouter: () => ({ push: mockPush, replace: vi.fn(), back: vi.fn() }),
  useParams: () => ({ locale: 'en' }),
  usePathname: () => '/',
}));

describe('EmergencyScreen', () => {
  it('should not render when type is NORMAL', () => {
    const { container } = render(<EmergencyScreen type="NORMAL" />);
    expect(container.firstChild).toBeNull();
  });

  it('should render emergency layout when type is EMERGENCY', () => {
    render(<EmergencyScreen type="EMERGENCY" />);
    expect(screen.getByText('EMERGENCY ALERT')).toBeDefined();
    expect(screen.getByText('Please seek medical attention immediately.')).toBeDefined();
  });

  it('should render crisis layout when type is CRISIS', () => {
    render(<EmergencyScreen type="CRISIS" />);
    expect(screen.getByText('CRISIS ALERT')).toBeDefined();
    expect(screen.getByText('Immediate emergency medical attention is required.')).toBeDefined();
  });

  it('should show Find Nearest Emergency Care button', () => {
    render(<EmergencyScreen type="EMERGENCY" />);
    expect(screen.getByText('Find Nearest Emergency Care')).toBeDefined();
  });
});
