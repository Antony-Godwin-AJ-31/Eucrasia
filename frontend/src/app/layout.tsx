import type { Metadata } from 'next';
import { IBM_Plex_Mono, Noto_Sans_Tamil } from 'next/font/google';
import './globals.css';

const ibmPlexMono = IBM_Plex_Mono({
  subsets: ['latin'],
  weight: ['400', '500', '600'],
  variable: '--font-mono',
  display: 'swap',
});

const notoSansTamil = Noto_Sans_Tamil({
  subsets: ['tamil'],
  weight: ['400', '500', '600', '700'],
  variable: '--font-tamil',
  display: 'swap',
});

export const metadata: Metadata = {
  title: 'Eucrasia | Connected Healthcare Platform',
  description:
    'Clinical assessment, remote wearable health monitoring, caregiver alerts, emergency facility discovery, and verified Indian medicine delivery.',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html
      lang="en"
      className={`${ibmPlexMono.variable} ${notoSansTamil.variable}`}
    >
      <body className="min-h-screen bg-[#FAF8F5] text-slate-900 font-serif antialiased">
        {children}
      </body>
    </html>
  );
}
