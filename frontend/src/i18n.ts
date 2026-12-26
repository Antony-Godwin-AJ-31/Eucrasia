import { getRequestConfig } from 'next-intl/server';

function humanizeMissingKey(key: string): string {
  const leaf = key.split('.').pop() || key;
  return leaf
    .replace(/([a-z0-9])([A-Z])/g, '$1 $2')
    .replace(/[_-]+/g, ' ')
    .replace(/\b\w/g, (ch) => ch.toUpperCase())
    .trim();
}

export default getRequestConfig(async ({ locale }) => {
  const locales = ['en', 'ta'];
  const activeLocale = locales.includes(locale as any) ? locale : 'en';

  return {
    locale: activeLocale,
    messages: (await import(`../messages/${activeLocale}.json`)).default,
    onError(error) {
      if (process.env.NODE_ENV === 'development') {
        console.warn('[i18n-server]', error.message);
      }
    },
    getMessageFallback({ key }) {
      return humanizeMissingKey(key);
    },
  };
});
