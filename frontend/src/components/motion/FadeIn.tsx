"use client";
import React from 'react';

interface FadeInProps {
  children: React.ReactNode;
  delay?: number;
  className?: string;
}

export const FadeIn = ({ children, className = '' }: FadeInProps) => {
  return (
    <div className={className}>
      {children}
    </div>
  );
};
