'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useLocale, useTranslations } from 'next-intl';
import {
  Home,
  ClipboardCheck,
  Activity,
  Users,
  Stethoscope,
  Ambulance,
  Pill,
  FileText,
  Truck,
  Languages,
  FolderKanban,
  Video,
  LayoutDashboard,
  ArrowLeft,
} from 'lucide-react';

type WorkspaceRole = 'patient' | 'clinician' | 'partner';

interface NavLinkItem {
  href: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  exact?: boolean;
  excludePrefix?: string;
}

export const NavRail = () => {
  const pathname = usePathname() || '/';
  const router = useRouter();
  const locale = useLocale();
  const t = useTranslations('nav');

  const inferRoleFromPath = (path: string): WorkspaceRole => {
    if (path.includes('/practitioner')) return 'clinician';
    if (path.includes('/delivery-partner')) return 'partner';
    return 'patient';
  };

  const [role, setRole] = useState<WorkspaceRole>(() => inferRoleFromPath(pathname));

  useEffect(() => {
    setRole(inferRoleFromPath(pathname));
  }, [pathname]);

  const switchLocale = () => {
    const newLocale = locale === 'en' ? 'ta' : 'en';
    const pathWithoutLocale = pathname.replace(`/${locale}`, '') || '/';
    router.push(`/${newLocale}${pathWithoutLocale}`);
  };

  const patientCareItems: NavLinkItem[] = [
    { href: `/${locale}`, label: t('home'), icon: Home, exact: true },
    { href: `/${locale}/assessment`, label: t('assessment'), icon: ClipboardCheck },
    {
      href: `/${locale}/rhm`,
      label: t('health_monitor'),
      icon: Activity,
      excludePrefix: `/${locale}/rhm/caregiver`,
    },
    {
      href: `/${locale}/pharmacy`,
      label: t('medicine_delivery'),
      icon: Pill,
      excludePrefix: `/${locale}/prescriptions`,
    },
    { href: `/${locale}/prescriptions`, label: t('prescriptions'), icon: FileText },
    { href: `/${locale}/emergency`, label: t('emergency'), icon: Ambulance },
  ];

  const familySafetyItems: NavLinkItem[] = [
    { href: `/${locale}/rhm/caregiver`, label: t('caregiver_portal'), icon: Users },
  ];

  const clinicianItems: NavLinkItem[] = [
    { href: `/${locale}/practitioner/login`, label: t('practitioners'), icon: Stethoscope },
    { href: `/${locale}/practitioner/cases`, label: t('cases'), icon: FolderKanban },
    { href: `/${locale}/practitioner/virtual-requests`, label: t('virtual_requests'), icon: Video },
  ];

  const partnerItems: NavLinkItem[] = [
    { href: `/${locale}/delivery-partner`, label: t('delivery_partner'), icon: Truck, exact: true },
    { href: `/${locale}/delivery-partner/dashboard`, label: t('partner_dashboard'), icon: LayoutDashboard },
  ];

  const renderGroup = (title: string, items: NavLinkItem[]) => (
    <div className="space-y-1">
      <div className="px-3 pb-1 text-[10px] font-bold uppercase tracking-[0.14em] text-slate-500">
        {title}
      </div>
      {items.map((item) => {
        const isActive = item.exact
          ? pathname === item.href || (item.href === `/${locale}` && pathname === `/${locale}`)
          : pathname.startsWith(item.href) && !(item.excludePrefix && pathname.startsWith(item.excludePrefix));
        const Icon = item.icon;
        return (
          <Link
            key={item.href}
            href={item.href}
            className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-[15px] transition-colors ${
              isActive
                ? 'bg-[#0F4C3A]/10 text-[#0F4C3A] border-l-2 border-[#0F4C3A] font-bold'
                : 'text-slate-700 hover:bg-[#F2EFE9] hover:text-slate-900 font-medium'
            }`}
          >
            <Icon className={`w-4 h-4 shrink-0 ${isActive ? 'text-[#0F4C3A]' : 'text-slate-500'}`} />
            <span className="truncate">{item.label}</span>
          </Link>
        );
      })}
    </div>
  );

  return (
    <aside className="hidden md:flex flex-col w-64 bg-[#FDFCF9] border-r border-[#E5E0D5] min-h-screen sticky top-0 py-6 px-4 justify-between shrink-0">
      <div className="space-y-6">
        <Link href={`/${locale}`} className="flex items-center gap-3 px-2 group">
          <div className="w-9 h-9 rounded-lg bg-[#0F4C3A] text-white flex items-center justify-center font-bold text-base shadow-sm">
            E
          </div>
          <div>
            <span className="text-slate-900 font-bold tracking-wide text-xl block leading-none">
              EUCRASIA
            </span>
            <span className="text-[10px] font-semibold text-[#0F4C3A] uppercase tracking-[0.16em] mt-1 block">
              Clinical Care Network
            </span>
          </div>
        </Link>

        {/* Role Workspace Switcher */}
        <div className="bg-[#F2EFE9] p-1 rounded-xl border border-[#E5E0D5] grid grid-cols-3 gap-1">
          {(
            [
              { id: 'patient', label: t('workspace_patient') },
              { id: 'clinician', label: t('workspace_clinician') },
              { id: 'partner', label: t('workspace_partner') },
            ] as const
          ).map((tab) => {
            const active = role === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => setRole(tab.id)}
                className={`py-1.5 px-1.5 rounded-lg text-xs font-semibold transition-all text-center truncate ${
                  active
                    ? 'bg-white text-[#0F4C3A] shadow-sm border border-[#E5E0D5]'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {tab.label}
              </button>
            );
          })}
        </div>

        <nav className="space-y-5">
          {role === 'patient' && (
            <>
              {renderGroup(t('group_patient_care'), patientCareItems)}
              {renderGroup(t('group_family_safety'), familySafetyItems)}
            </>
          )}

          {role === 'clinician' && (
            <>
              {renderGroup(t('group_clinician'), clinicianItems)}
              <div className="pt-2 border-t border-[#E5E0D5]">
                <Link
                  href={`/${locale}`}
                  onClick={() => setRole('patient')}
                  className="flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-semibold text-slate-600 hover:bg-[#F2EFE9] hover:text-[#0F4C3A]"
                >
                  <ArrowLeft className="w-3.5 h-3.5" />
                  <span>{t('back_to_patient')}</span>
                </Link>
              </div>
            </>
          )}

          {role === 'partner' && (
            <>
              {renderGroup(t('group_logistics'), partnerItems)}
              <div className="pt-2 border-t border-[#E5E0D5]">
                <Link
                  href={`/${locale}`}
                  onClick={() => setRole('patient')}
                  className="flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-semibold text-slate-600 hover:bg-[#F2EFE9] hover:text-[#0F4C3A]"
                >
                  <ArrowLeft className="w-3.5 h-3.5" />
                  <span>{t('back_to_patient')}</span>
                </Link>
              </div>
            </>
          )}
        </nav>
      </div>

      <div className="pt-4 border-t border-[#E5E0D5] space-y-2">
        <button
          onClick={switchLocale}
          className="flex items-center justify-center gap-2 px-3 py-2.5 rounded-lg text-xs font-semibold text-slate-800 hover:bg-[#F2EFE9] w-full transition-colors border border-[#E5E0D5] bg-white"
        >
          <Languages className="w-4 h-4 text-[#0F4C3A]" />
          <span>{locale === 'en' ? 'Switch to Tamil (தமிழ்)' : 'Switch to English'}</span>
        </button>
      </div>
    </aside>
  );
};
