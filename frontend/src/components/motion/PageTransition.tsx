"use client";
import React from 'react';

export const PageTransition = ({ children }: { children: React.ReactNode }) => {
  return (
    <div className="w-full flex-1 flex flex-col">
      {children}
    </div>
  );
};
