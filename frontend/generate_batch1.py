import os
import json

base_dir = r"d:\Eucrasia\frontend"

files = {
    "package.json": """{
  "name": "eucrasia-frontend",
  "version": "0.1.0",
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start",
    "test": "vitest run",
    "test:watch": "vitest",
    "lint": "next lint"
  },
  "dependencies": {
    "next": "14.2.15",
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    "next-intl": "^3.20.0",
    "framer-motion": "^11.9.0",
    "zustand": "^4.5.5",
    "axios": "^1.7.7",
    "@tailwindcss/typography": "^0.5.15"
  },
  "devDependencies": {
    "typescript": "^5.6.3",
    "@types/react": "^18.3.11",
    "@types/react-dom": "^18.3.0",
    "@types/node": "^22.7.5",
    "tailwindcss": "^3.4.14",
    "postcss": "^8.4.47",
    "autoprefixer": "^10.4.20",
    "vitest": "^2.1.3",
    "@vitejs/plugin-react": "^4.3.2",
    "@testing-library/react": "^16.0.1",
    "@testing-library/jest-dom": "^6.5.0",
    "@testing-library/user-event": "^14.5.2",
    "jsdom": "^25.0.1"
  }
}""",
    "tsconfig.json": """{
  "compilerOptions": {
    "target": "es5",
    "lib": ["dom", "dom.iterable", "esnext"],
    "allowJs": true,
    "skipLibCheck": true,
    "strict": true,
    "noEmit": true,
    "esModuleInterop": true,
    "module": "esnext",
    "moduleResolution": "bundler",
    "resolveJsonModule": true,
    "isolatedModules": true,
    "jsx": "preserve",
    "incremental": true,
    "plugins": [
      {
        "name": "next"
      }
    ],
    "paths": {
      "@/*": ["./src/*"]
    }
  },
  "include": ["next-env.d.ts", "**/*.ts", "**/*.tsx", ".next/types/**/*.ts"],
  "exclude": ["node_modules"]
}""",
    "tailwind.config.ts": """import type { Config } from 'tailwindcss';

const config: Config = {
  darkMode: false,
  content: [
    './src/pages/**/*.{js,ts,jsx,tsx,mdx}',
    './src/components/**/*.{js,ts,jsx,tsx,mdx}',
    './src/app/**/*.{js,ts,jsx,tsx,mdx}',
    './src/modules/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        pb: {
          950: '#070B22',
          900: '#0A0F2E',
          800: '#0D1547',
          700: '#112060',
          600: '#1A3080',
          500: '#1C3FAA',
          400: '#2952CC',
          300: '#4A70E0',
          200: '#7093F0',
          100: '#A8BCF7',
          50: '#D4E0FB',
        },
        ga: {
          600: '#0E8A62',
          500: '#16A97C',
          400: '#2BC593',
          300: '#5DDDB2',
          100: '#CDFAEE',
        },
        surface: {
          1: 'rgba(255,255,255,0.04)',
          2: 'rgba(255,255,255,0.08)',
        },
        border: {
          subtle: 'rgba(255,255,255,0.10)',
        },
        text: {
          primary: '#EEF3FE',
          secondary: '#A8BCF7',
          muted: 'rgba(168,188,247,0.60)',
        }
      },
      fontFamily: {
        sans: ['Inter', 'Noto Sans Tamil', 'sans-serif'],
      },
    },
  },
  plugins: [
    require('@tailwindcss/typography'),
  ],
};
export default config;""",
    "next.config.ts": """import createNextIntlPlugin from 'next-intl/plugin';

const withNextIntl = createNextIntlPlugin('./src/i18n.ts');

export default withNextIntl({
  reactStrictMode: true,
});""",
    "vitest.config.ts": """import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
import { resolve } from 'path';

export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./tests/setup.ts'],
    alias: { '@': resolve(__dirname, 'src') },
  },
});""",
    "vercel.json": """{
  "framework": "nextjs",
  "buildCommand": "pnpm build",
  "outputDirectory": ".next",
  "env": {
    "NEXT_PUBLIC_API_URL": "https://eucrasia-backend.onrender.com"
  }
}""",
    ".env.example": """NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_APP_ENV=development""",
    ".env.local": """NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_APP_ENV=development""",
    "public/favicon.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
  <rect width="100" height="100" rx="20" fill="#1C3FAA" />
  <path d="M 30 30 L 70 30 L 70 45 L 45 45 L 45 55 L 65 55 L 65 70 L 30 70 Z" fill="#16A97C" />
</svg>""",
    "messages/en.json": """{
  "nav": {
    "home": "Home",
    "assessment": "Assessment",
    "practitioners": "Practitioners",
    "about": "About",
    "language_switch": "Switch to Tamil"
  },
  "hero": {
    "headline": "Your Health, Your Privacy",
    "subheadline": "A privacy-conscious healthcare platform for your complete wellbeing.",
    "cta_primary": "Start Assessment",
    "cta_secondary": "For Practitioners"
  },
  "features": {
    "title": "Manage your health with Eucrasia",
    "physical_health": "Physical Health",
    "psychological_health": "Psychological Health",
    "physiological_health": "Physiological Health",
    "ai_assessment": "AI Assessment",
    "practitioner_care": "Practitioner Care",
    "privacy_first": "Privacy First"
  },
  "assessment": {
    "title": "Health Assessment",
    "description": "Evaluate your current health status with our advanced AI tools.",
    "start_cta": "Begin Assessment",
    "features_list_1": "Private",
    "features_list_2": "AI-Assisted",
    "features_list_3": "Fast",
    "no_account_needed": "No account required to begin."
  },
  "practitioner": {
    "login_title": "Practitioner Login",
    "email_label": "Email",
    "password_label": "Password",
    "login_cta": "Login",
    "dashboard_title": "Dashboard",
    "dashboard_welcome": "Welcome back",
    "role_badge": "Practitioner",
    "new_consultation": "New Consultation",
    "view_cases": "View Cases",
    "settings": "Settings",
    "logout": "Logout",
    "phase_2_coming": "Phase 2 Coming Soon"
  },
  "common": {
    "loading": "Loading...",
    "error_generic": "An error occurred. Please try again.",
    "back": "Back",
    "continue": "Continue",
    "submit": "Submit",
    "cancel": "Cancel"
  },
  "footer": {
    "tagline": "Eucrasia: A privacy-conscious healthcare platform.",
    "copyright": "© 2026 Eucrasia. All rights reserved."
  },
  "a11y": {
    "skip_to_main": "Skip to main content",
    "open_menu": "Open menu",
    "close_menu": "Close menu"
  }
}""",
    "messages/ta.json": """{
  "nav": {
    "home": "முகப்பு",
    "assessment": "மதிப்பீடு",
    "practitioners": "மருத்துவர்கள்",
    "about": "பற்றி",
    "language_switch": "ஆங்கிலத்திற்கு மாறுக"
  },
  "hero": {
    "headline": "உங்கள் ஆரோக்கியம், உங்கள் தனியுரிமை",
    "subheadline": "உங்கள் முழுமையான நல்வாழ்விற்கான தனியுரிமை-உணர்வு சுகாதார தளம்.",
    "cta_primary": "மதிப்பீட்டை தொடங்கு",
    "cta_secondary": "மருத்துவர்களுக்கு"
  },
  "features": {
    "title": "Eucrasia உடன் உங்கள் ஆரோக்கியத்தை நிர்வகிக்கவும்",
    "physical_health": "உடல் ஆரோக்கியம்",
    "psychological_health": "உளவியல் ஆரோக்கியம்",
    "physiological_health": "உடலியல் ஆரோக்கியம்",
    "ai_assessment": "AI மதிப்பீடு",
    "practitioner_care": "மருத்துவர் பராமரிப்பு",
    "privacy_first": "தனியுரிமை முதலில்"
  },
  "assessment": {
    "title": "சுகாதார மதிப்பீடு",
    "description": "எங்கள் மேம்பட்ட AI கருவிகள் மூலம் உங்கள் தற்போதைய சுகாதார நிலையை மதிப்பிடுங்கள்.",
    "start_cta": "மதிப்பீட்டை தொடங்கு",
    "features_list_1": "தனியார்",
    "features_list_2": "AI-உதவி",
    "features_list_3": "வேகமாக",
    "no_account_needed": "தொடங்க கணக்கு தேவையில்லை."
  },
  "practitioner": {
    "login_title": "மருத்துவர் உள்நுழைவு",
    "email_label": "மின்னஞ்சல்",
    "password_label": "கடவுச்சொல்",
    "login_cta": "உள்நுழைய",
    "dashboard_title": "கட்டுப்பாட்டு அறை",
    "dashboard_welcome": "மீண்டும் வருக",
    "role_badge": "மருத்துவர்",
    "new_consultation": "புதிய ஆலோசனை",
    "view_cases": "வழக்குகளைக் காண்க",
    "settings": "அமைப்புகள்",
    "logout": "வெளியேறு",
    "phase_2_coming": "கட்டம் 2 விரைவில்"
  },
  "common": {
    "loading": "ஏற்றுகிறது...",
    "error_generic": "ஒரு பிழை ஏற்பட்டது. மீண்டும் முயற்சிக்கவும்.",
    "back": "திரும்பிச் செல்",
    "continue": "தொடரவும்",
    "submit": "சமர்ப்பிக்கவும்",
    "cancel": "ரத்துசெய்"
  },
  "footer": {
    "tagline": "Eucrasia: ஒரு தனியுரிமை-உணர்வு சுகாதார தளம்.",
    "copyright": "© 2026 Eucrasia. அனைத்து உரிமைகளும் பாதுகாக்கப்பட்டவை."
  },
  "a11y": {
    "skip_to_main": "முக்கிய உள்ளடக்கத்திற்குச் செல்லவும்",
    "open_menu": "மெனுவைத் திற",
    "close_menu": "மெனுவை மூடு"
  }
}""",
    "src/middleware.ts": """import createMiddleware from 'next-intl/middleware';

export default createMiddleware({
  locales: ['en', 'ta'],
  defaultLocale: 'en',
});

export const config = {
  matcher: ['/((?!api|_next|_vercel|.*\\\\..*).*)'],
};""",
    "src/i18n.ts": """import { getRequestConfig } from 'next-intl/server';
import { notFound } from 'next/navigation';

export default getRequestConfig(async ({ locale }) => {
  const locales = ['en', 'ta'];
  if (!locales.includes(locale as any)) notFound();

  return {
    messages: (await import(`../messages/${locale}.json`)).default,
  };
});""",
    "src/types/auth.ts": """export interface PractitionerInfo {
  id: string;
  name: string;
  email: string;
  role: string;
}""",
    "src/types/patient.ts": """export interface PatientSession {
  id: string;
  startedAt: string;
}""",
    "src/types/ai.ts": """export interface AIAssessmentResult {
  confidence: number;
  recommendation: string;
}"""
}

for rel_path, content in files.items():
    abs_path = os.path.join(base_dir, rel_path)
    os.makedirs(os.path.dirname(abs_path), exist_ok=True)
    with open(abs_path, 'w', encoding='utf-8') as f:
        f.write(content)

print("Batch 1 created.")
