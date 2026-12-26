"use client";
import React from 'react';

export const SectionReveal = ({ children, className = '' }: { children: React.ReactNode; className?: string }) => {
  return (
    <section className={className}>
      {children}
    </section>
  );
};
