"use client";
import React from 'react';
import { motion } from 'framer-motion';

export const CoreValuesModule = () => {
  return (
    <section className="py-32 bg-pb-900 w-full border-t border-border-subtle overflow-hidden">
      <div className="max-w-7xl mx-auto px-6 md:px-12 flex flex-col gap-32">
        
        {/* Section 1 */}
        <div className="flex flex-col lg:flex-row items-center gap-16">
          <motion.div 
            className="flex-1 w-full"
            initial={{ opacity: 0, x: -50 }}
            whileInView={{ opacity: 1, x: 0 }}
            viewport={{ once: true, margin: "-100px" }}
            transition={{ duration: 0.7, ease: "easeOut" }}
          >
            <img 
              src="/core_1.png" 
              alt="Secure Health Platform" 
              className="w-full rounded-2xl shadow-2xl border border-border-subtle object-cover bg-pb-800"
            />
          </motion.div>
          <motion.div 
            className="flex-1 w-full space-y-6"
            initial={{ opacity: 0, x: 50 }}
            whileInView={{ opacity: 1, x: 0 }}
            viewport={{ once: true, margin: "-100px" }}
            transition={{ duration: 0.7, ease: "easeOut", delay: 0.2 }}
          >
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-ga-900/50 border border-ga-500/30 text-ga-400 text-xs font-bold uppercase tracking-widest mb-2">
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"></path></svg>
              Verified & Secure
            </div>
            <h2 className="text-3xl md:text-5xl font-bold text-white leading-tight">
              Verified Medical Consultations, Redefined.
            </h2>
            <p className="text-lg text-text-secondary leading-relaxed">
              Eucrasia is built on verified clinician credentials and private patient sessions. We bridge the gap between patients and healthcare practitioners through structured intake and encrypted transport channels. 
            </p>
            <ul className="space-y-4 pt-4">
              {[
                "Instant AI-driven symptom triaging before you meet the doctor.",
                "Strict verification protocols for every practitioner on the network.",
                "Protected medical records and authenticated tele-consultation rooms.",
                "Seamless post-consultation digital prescriptions and follow-ups."
              ].map((item, i) => (
                <li key={i} className="flex items-start">
                  <svg className="w-6 h-6 text-ga-500 shrink-0 mr-3 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                  </svg>
                  <span className="text-text-primary text-base">{item}</span>
                </li>
              ))}
            </ul>
          </motion.div>
        </div>

        {/* Section 2 */}
        <div className="flex flex-col lg:flex-row-reverse items-center gap-16">
          <motion.div 
            className="flex-1 w-full"
            initial={{ opacity: 0, x: 50 }}
            whileInView={{ opacity: 1, x: 0 }}
            viewport={{ once: true, margin: "-100px" }}
            transition={{ duration: 0.7, ease: "easeOut" }}
          >
            <img 
              src="/core_2.png" 
              alt="Geographic Health Network" 
              className="w-full rounded-2xl shadow-2xl border border-border-subtle object-cover bg-pb-800"
            />
          </motion.div>
          <motion.div 
            className="flex-1 w-full space-y-6"
            initial={{ opacity: 0, x: -50 }}
            whileInView={{ opacity: 1, x: 0 }}
            viewport={{ once: true, margin: "-100px" }}
            transition={{ duration: 0.7, ease: "easeOut", delay: 0.2 }}
          >
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-sy-900/50 border border-sy-500/30 text-sy-400 text-xs font-bold uppercase tracking-widest mb-2">
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M3.055 11H5a2 2 0 012 2v1a2 2 0 002 2 2 2 0 012 2v2.945M8 3.935V5.5A2.5 2.5 0 0010.5 8h.5a2 2 0 012 2 2 2 0 104 0 2 2 0 012-2h1.064M15 20.488V18a2 2 0 012-2h3.064M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>
              Live Geographic Network
            </div>
            <h2 className="text-3xl md:text-5xl font-bold text-white leading-tight">
              A Connected Health Grid That Never Sleeps.
            </h2>
            <p className="text-lg text-text-secondary leading-relaxed">
              When every second counts, a static directory isn't enough. Eucrasia's live geographic network continuously sweeps your surroundings to map real-time availability of critical medical resources.
            </p>
            <ul className="space-y-4 pt-4">
              {[
                "Live OSM integration to map out all surrounding hospitals instantly.",
                "Dynamic ambulance dispatching correlated with real hospital locations.",
                "Automated 24/7 Over-The-Counter (OTC) medicine delivery network.",
                "Real-time tracking of partner agents from pharmacy to your door."
              ].map((item, i) => (
                <li key={i} className="flex items-start">
                  <svg className="w-6 h-6 text-sy-500 shrink-0 mr-3 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                  </svg>
                  <span className="text-text-primary text-base">{item}</span>
                </li>
              ))}
            </ul>
          </motion.div>
        </div>

      </div>
    </section>
  );
};
