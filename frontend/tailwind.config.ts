import type { Config } from 'tailwindcss';

const config: Config = {
  content: [
    './src/pages/**/*.{js,ts,jsx,tsx,mdx}',
    './src/components/**/*.{js,ts,jsx,tsx,mdx}',
    './src/app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Times New Roman"', 'Times', 'Georgia', 'var(--font-tamil)', 'serif'],
        mono: ['var(--font-mono)', 'ui-monospace', 'monospace'],
        serif: ['"Times New Roman"', 'Times', 'Georgia', 'var(--font-tamil)', 'serif'],
      },
      colors: {
        pb: {
          50: '#F0FDFA',
          100: '#CCFBF1',
          200: '#99F6E4',
          300: '#5EEAD4',
          400: '#0D9488',
          500: '#0F766E',
          600: '#115E59',
          700: '#134E4A',
          800: '#0F172A',
          900: '#0F172A',
          950: '#020617',
        },
        ga: {
          100: '#DCFCE7',
          300: '#86EFAC',
          400: '#10B981',
          500: '#059669',
          600: '#047857',
        },
        sy: {
          50: '#EFF6FF',
          400: '#2563EB',
          500: '#1D4ED8',
          600: '#1E40AF',
          900: '#1E3A8A',
        },
        surface: {
          1: '#FFFFFF',
          2: '#FAF8F5',
          3: '#F2EFE9',
        },
        border: {
          subtle: '#E5E0D5',
        },
        text: {
          primary: '#0F172A',
          secondary: '#475569',
          muted: '#64748B',
        },
      },
    },
  },
  plugins: [],
};
export default config;
