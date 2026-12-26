import React from 'react';
import Link from 'next/link';

export default function NotFound() {
  return (
    <div className="flex-1 flex flex-col items-center justify-center min-h-[70vh] bg-pb-900 text-center px-4">
      <h1 className="text-8xl font-bold text-pb-300 mb-4">404</h1>
      <h2 className="text-2xl text-white mb-8">Page Not Found</h2>
      <Link href="/" className="inline-flex justify-center items-center h-12 px-6 font-medium rounded-lg bg-pb-500 hover:bg-pb-400 text-white transition-colors">
        Back to Home
      </Link>
    </div>
  );
}
