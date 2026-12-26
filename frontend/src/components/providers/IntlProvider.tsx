'use client';

import React from 'react';
import { NextIntlClientProvider, AbstractIntlMessages } from 'next-intl';

function humanizeMissingKey(key: string): string {
  const leaf = key.split('.').pop() || key;
  return leaf
    .replace(/([a-z0-9])([A-Z])/g, '$1 $2')
    .replace(/[_-]+/g, ' ')
    .replace(/\b\w/g, (ch) => ch.toUpperCase())
    .trim();
}

export function IntlProvider({
  messages,
  locale,
  children,
}: {
  messages: AbstractIntlMessages;
  locale: string;
  children: React.ReactNode;
}) {
  return (
    <NextIntlClientProvider
      messages={messages}
      locale={locale}
      onError={(error) => {
        if (process.env.NODE_ENV === 'development') {
          console.warn('[i18n]', error.message);
        }
      }}
      getMessageFallback={({ key }) => humanizeMissingKey(key)}
    >
      {children}
    </NextIntlClientProvider>
  );
}
