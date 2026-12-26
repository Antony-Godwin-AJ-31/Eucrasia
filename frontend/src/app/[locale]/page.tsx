'use client';

import React from 'react';
import Link from 'next/link';
import {
  ClipboardCheck,
  Activity,
  Users,
  Stethoscope,
  Ambulance,
  Pill,
  FileText,
  Truck,
  ArrowRight,
  Bluetooth,
  GitBranch,
  Link2,
  SlidersHorizontal,
  ShieldCheck,
  KeyRound,
  HeartPulse,
  MapPinned,
} from 'lucide-react';

export default function LandingPage({ params }: { params?: { locale?: string } }) {
  const activeLocale = params?.locale || 'en';

  const workflows = [
    {
      step: '01',
      mode: 'optional' as const,
      modeLabel: 'Optional Link',
      routeTag: 'Assessment -> Practitioner',
      title: 'Structured Health Assessment to Practitioner',
      desc: 'Complete a symptom, history, and vital sign intake for AI triage guidance. Choose whether to share your case with a licensed practitioner for clinical review or keep it private.',
      href: `/${activeLocale}/assessment/flow`,
      cta: 'Start Health Assessment',
      icon: ClipboardCheck,
    },
    {
      step: '02',
      mode: 'optional' as const,
      modeLabel: 'Optional Link',
      routeTag: 'Practitioner -> Delivery Partner',
      title: 'Practitioner Evaluation & Prescription Builder',
      desc: 'Clinicians review shared cases, record diagnostic care plans, and issue structured prescriptions from the Indian Medicine Catalog only when medication is required.',
      href: `/${activeLocale}/practitioner/login`,
      cta: 'Open Practitioner Portal',
      icon: Stethoscope,
    },
    {
      step: '03',
      mode: 'mandatory' as const,
      modeLabel: 'Mandatory Link',
      routeTag: 'Health Monitor <-> Caregiver',
      title: 'Health Monitor, Universal Bluetooth & Caregiver Pairing',
      desc: 'Connect any Bluetooth monitoring device or mobile health export (Apple Health, Health Connect, Samsung Health) and pair a family caregiver via 6-character pin.',
      href: `/${activeLocale}/rhm`,
      cta: 'Open Health Monitor',
      icon: Activity,
    },
    {
      step: '04',
      mode: 'optional' as const,
      modeLabel: 'Optional Link',
      routeTag: 'Caregiver -> Emergency Radar',
      title: 'Caregiver Oversight to Emergency Hospital Dispatch',
      desc: 'Paired caregivers review real-time vitals, acknowledge alerts, inspect live patient GPS coordinates, and enable optional emergency escalation to nearby hospitals.',
      href: `/${activeLocale}/rhm/caregiver`,
      cta: 'Open Caregiver Portal',
      icon: Users,
    },
    {
      step: '05',
      mode: 'mandatory' as const,
      modeLabel: 'Mandatory Link',
      routeTag: 'Medicine Dispensary -> Delivery Partner',
      title: 'Indian Medicine Dispensary to Delivery Partner',
      desc: 'Browse 246,068 active Indian medicines across OTC, Schedule H, H1, and controlled categories. Direct OTC and prescription orders dispatch directly to online partners.',
      href: `/${activeLocale}/pharmacy`,
      cta: 'Browse Indian Medicines',
      icon: Pill,
    },
  ];

  const quickPortals = [
    {
      title: 'Connect Wearables & Apps',
      sub: 'Universal Bluetooth GATT + Health App Imports',
      href: `/${activeLocale}/rhm/devices/add`,
      icon: Bluetooth,
    },
    {
      title: 'My Prescriptions',
      sub: 'Checkout clinician-issued digital prescriptions',
      href: `/${activeLocale}/prescriptions`,
      icon: FileText,
    },
    {
      title: 'Emergency Hospital & EMS Radar',
      sub: 'Non-SOS facility map, road ETAs & India 112 / 108 info',
      href: `/${activeLocale}/emergency`,
      icon: Ambulance,
    },
    {
      title: 'Delivery Partner Portal',
      sub: 'Pharmacy pickups & OTP-verified dropoffs',
      href: `/${activeLocale}/delivery-partner`,
      icon: Truck,
    },
  ];

  const capabilityStrip = [
    { icon: Pill, label: '246,068 Indian Medicines Indexed' },
    { icon: HeartPulse, label: 'Universal BLE & App Bridge Sync' },
    { icon: MapPinned, label: 'Road-Routed India EMS Radar' },
    { icon: KeyRound, label: 'OTP-Verified Courier Handover' },
  ];

  return (
    <div className="min-h-screen bg-[#FAF8F5] text-slate-900">
      {/* Editorial Clinical Hero */}
      <section className="bg-gradient-to-b from-white via-[#FAF8F5] to-[#F3EFE6] border-b border-[#E5E0D5]">
        <div className="max-w-7xl mx-auto px-6 py-10 md:py-12 grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-10 items-center">
          <div className="lg:col-span-7 space-y-5">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#0F4C3A]/10 border border-[#0F4C3A]/20 text-[#0F4C3A] text-xs font-semibold tracking-wide">
              <GitBranch className="w-3.5 h-3.5" /> Connected Clinical Care, Monitoring &amp; Pharmacy Network
            </div>

            <h1 className="text-3xl sm:text-4xl lg:text-[42px] font-bold text-slate-900 tracking-tight leading-[1.14] max-w-2xl">
              Coordinated Healthcare from Assessment to Recovery.
            </h1>

            <p className="text-base text-slate-700 leading-relaxed max-w-2xl">
              Eucrasia unites structured symptom triage, universal Bluetooth and mobile health monitoring, family caregiver oversight, rapid Indian emergency hospital routing, and doorstep pharmacy fulfillment inside one disciplined clinical workspace.
            </p>

            {/* Clear CTA Hierarchy: Primary + Secondary (SOS handled by persistent floating button) */}
            <div className="flex flex-wrap items-center gap-3 pt-1">
              <Link
                href={`/${activeLocale}/assessment/flow`}
                className="inline-flex items-center gap-2 px-6 py-3 bg-[#0F4C3A] hover:bg-[#0B3B2D] text-white font-semibold rounded-xl text-sm shadow-sm transition-colors"
              >
                Start Health Assessment <ArrowRight className="w-4 h-4" />
              </Link>
              <Link
                href={`/${activeLocale}/pharmacy`}
                className="inline-flex items-center gap-2 px-6 py-3 bg-white border border-[#D4CEC1] hover:border-[#0F4C3A] hover:bg-[#FDFCF9] text-slate-900 font-semibold rounded-xl text-sm transition-colors"
              >
                <Pill className="w-4 h-4 text-[#0F4C3A]" /> Browse Indian Medicines
              </Link>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 pt-3 border-t border-[#E5E0D5]">
              {capabilityStrip.map((item) => {
                const Icon = item.icon;
                return (
                  <div
                    key={item.label}
                    className="flex items-center gap-2 text-xs font-medium text-slate-700"
                  >
                    <Icon className="w-3.5 h-3.5 text-[#0F4C3A] shrink-0" />
                    <span className="leading-snug">{item.label}</span>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="lg:col-span-5 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-1 gap-3">
            {quickPortals.map((item) => {
              const Icon = item.icon;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className="bg-white/95 hover:bg-white border border-[#E5E0D5] hover:border-[#0F4C3A]/60 rounded-xl p-3.5 flex items-center justify-between gap-4 transition-all shadow-xs hover:shadow-sm"
                >
                  <div className="flex items-center gap-3.5">
                    <div className="p-2.5 rounded-lg bg-[#F2EFE9] border border-[#E5E0D5] text-[#0F4C3A] shrink-0">
                      <Icon className="w-5 h-5" />
                    </div>
                    <div>
                      <h2 className="text-sm font-bold text-slate-900">{item.title}</h2>
                      <p className="text-xs text-slate-600 mt-0.5">{item.sub}</p>
                    </div>
                  </div>
                  <ArrowRight className="w-4 h-4 text-slate-400 shrink-0" />
                </Link>
              );
            })}
          </div>
        </div>
      </section>

      {/* Connected Workflows Section */}
      <section className="max-w-7xl mx-auto px-6 py-12 space-y-7">
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 border-b border-[#E5E0D5] pb-5">
          <div className="max-w-2xl">
            <p className="text-xs font-bold uppercase tracking-[0.16em] text-[#0F4C3A] mb-1">
              Platform Architecture
            </p>
            <h2 className="text-2xl md:text-3xl font-bold text-slate-900">
              Five Connected Care Workflows
            </h2>
            <p className="text-sm text-slate-700 mt-1.5 leading-relaxed">
              Clear clinical boundaries across every role: patients choose when clinicians review assessments, practitioners prescribe only when indicated, and caregivers stay paired for live monitoring.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-900 border border-emerald-200 font-semibold">
              <Link2 className="w-3 h-3" /> Mandatory Link
            </span>
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-amber-50 text-amber-900 border border-amber-200 font-semibold">
              <SlidersHorizontal className="w-3 h-3" /> Optional Link
            </span>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {workflows.map((wf) => {
            const Icon = wf.icon;
            const isMandatory = wf.mode === 'mandatory';
            return (
              <div
                key={wf.step}
                className="bg-white border border-[#E5E0D5] hover:border-[#0F4C3A]/50 rounded-2xl p-6 flex flex-col justify-between gap-5 shadow-xs hover:shadow-md transition-all"
              >
                <div className="space-y-3.5">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="text-lg font-bold text-[#0F4C3A]">{wf.step}</span>
                      <span
                        className={`inline-flex items-center gap-1 text-[11px] font-semibold px-2.5 py-0.5 rounded-full border ${
                          isMandatory
                            ? 'bg-emerald-50 text-emerald-900 border-emerald-200'
                            : 'bg-amber-50 text-amber-900 border-amber-200'
                        }`}
                      >
                        {isMandatory ? (
                          <Link2 className="w-3 h-3" />
                        ) : (
                          <SlidersHorizontal className="w-3 h-3" />
                        )}
                        {wf.modeLabel}
                      </span>
                    </div>
                    <div className="p-2 rounded-lg bg-[#F2EFE9] border border-[#E5E0D5] text-[#0F4C3A]">
                      <Icon className="w-4 h-4" />
                    </div>
                  </div>

                  <div>
                    <p className="text-[11px] font-mono font-semibold text-slate-500 uppercase tracking-wide">
                      {wf.routeTag}
                    </p>
                    <h3 className="text-base font-bold text-slate-900 mt-1">{wf.title}</h3>
                  </div>

                  <p className="text-xs sm:text-[13px] text-slate-700 leading-relaxed">{wf.desc}</p>
                </div>

                <div className="pt-3 border-t border-[#F2EFE9] flex items-center justify-between">
                  <Link
                    href={wf.href}
                    className="inline-flex items-center gap-1.5 text-xs font-bold text-[#0F4C3A] hover:text-[#0B3B2D]"
                  >
                    {wf.cta} <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                  <ShieldCheck className="w-4 h-4 text-slate-300" />
                </div>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
