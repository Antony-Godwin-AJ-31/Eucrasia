import React from 'react';
import Link from 'next/link';

export default function NotFound() {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', minHeight: '100vh', fontFamily: 'sans-serif', backgroundColor: '#0f172a', color: '#f8fafc' }}>
      <h1 style={{ fontSize: '3rem', margin: 0 }}>404</h1>
      <p style={{ color: '#94a3b8' }}>Page Not Found</p>
      <Link href="/en" style={{ color: '#38bdf8', textDecoration: 'underline', marginTop: '1rem', fontWeight: 600 }}>Return Home</Link>
    </div>
  );
}
