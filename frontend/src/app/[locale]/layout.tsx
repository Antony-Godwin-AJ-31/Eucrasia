import React from 'react';
import { getMessages } from 'next-intl/server';
import { AppShell } from '@/components/shell/AppShell';
import { MotionConfig } from '@/components/motion/MotionConfig';
import { GoogleAuthProvider } from '@/components/providers/GoogleAuthProvider';
import { IntlProvider } from '@/components/providers/IntlProvider';

export default async function LocaleLayout({
  children,
  params: { locale }
}: {
  children: React.ReactNode;
  params: { locale: string };
}) {
  const messages = await getMessages();

  return (
    <IntlProvider messages={messages} locale={locale}>
      <GoogleAuthProvider>
        <MotionConfig>
          <AppShell>
            {children}
          </AppShell>
        </MotionConfig>
      </GoogleAuthProvider>
    </IntlProvider>
  );
}
