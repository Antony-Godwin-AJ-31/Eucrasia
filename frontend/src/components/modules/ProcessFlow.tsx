"use client";
import React from 'react';

export const ProcessFlow = () => {
  const steps = ['Share Symptoms', 'AI Assessment', 'Practitioner Review', 'Care Plan'];

  return (
    <section className="py-24 bg-pb-900 border-t border-border-subtle w-full">
      <div className="max-w-7xl mx-auto px-6 md:px-12">
        <h2 className="text-3xl font-bold text-white mb-16 text-center">How It Works</h2>
        
        <div className="flex flex-col md:flex-row relative">
          <div className="absolute top-1/2 left-0 w-full h-0.5 bg-pb-800 -translate-y-1/2 hidden md:block z-0"></div>
          <div className="absolute left-6 top-0 h-full w-0.5 bg-pb-800 md:hidden z-0"></div>
          
          {steps.map((step, index) => (
            <div key={index} className="flex-1 flex md:flex-col items-center relative z-10 mb-10 md:mb-0">
              <div className="w-12 h-12 rounded-full bg-pb-900 border-2 border-pb-500 flex items-center justify-center text-white font-bold text-lg mb-0 md:mb-6 shrink-0 z-10">
                {index + 1}
              </div>
              <div className="ml-6 md:ml-0 md:text-center text-text-primary font-medium">
                {step}
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
};
