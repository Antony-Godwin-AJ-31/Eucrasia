"use client";
import React from 'react';

export const StatBar = () => {
  const stats = [
    { label: 'Active Users', value: '10k+' },
    { label: 'Consultations', value: '50k+' },
    { label: 'Practitioners', value: '500+' },
  ];

  return (
    <div className="w-full bg-pb-800 border-y border-border-subtle py-8">
      <div className="max-w-7xl mx-auto px-6 md:px-12 flex flex-col md:flex-row justify-around items-center gap-8">
        {stats.map((stat, i) => (
          <div key={i} className="text-center">
            <div className="text-3xl font-bold text-white mb-2">{stat.value}</div>
            <div className="text-text-secondary text-sm uppercase tracking-wider">{stat.label}</div>
          </div>
        ))}
      </div>
    </div>
  );
};
