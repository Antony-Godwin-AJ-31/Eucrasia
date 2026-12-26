import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { AppShell } from '@/components/shell/AppShell';

describe('AppShell', () => {
  it('renders children content', () => {
    render(<AppShell><div data-testid="child">Test Content</div></AppShell>);
    expect(screen.getByTestId('child')).toBeInTheDocument();
  });

  it('skip link is present', () => {
    render(<AppShell>Test Content</AppShell>);
    expect(screen.getByText('skip_to_main')).toBeInTheDocument();
  });
});