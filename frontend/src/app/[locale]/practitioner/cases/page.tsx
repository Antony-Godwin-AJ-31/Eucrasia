'use client';
import React, { useEffect, useState } from 'react';
import { useTranslations } from 'next-intl';
import { useParams } from 'next/navigation';
import Link from 'next/link';
import { ArrowLeft, ArrowRight, AlertTriangle, CheckCircle2, Clock } from 'lucide-react';
import { withAuth } from '@/lib/auth/withAuth';
import { Button } from '@/components/ui/Button';
import { getCases } from '@/lib/api/cases';

function CaseQueuePage() {
  const t = useTranslations('practitioner');
  const params = useParams();
  const locale = (params?.locale as string) || 'en';

  const [cases, setCases] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState<string>('ALL');
  const [urgencyFilter, setUrgencyFilter] = useState<string>('ALL');

  useEffect(() => {
    const fetchCases = async () => {
      setLoading(true);
      try {
        const filters: any = {};
        if (statusFilter !== 'ALL') filters.status = statusFilter;
        if (urgencyFilter !== 'ALL') filters.urgency = urgencyFilter;
        const res = await getCases(filters);
        const list = Array.isArray(res) ? res : res?.items || [];
        setCases(list);
      } catch (err) {
        console.error('Failed to load cases', err);
      } finally {
        setLoading(false);
      }
    };
    fetchCases();
  }, [statusFilter, urgencyFilter]);

  const getUrgencyBadge = (urgency: string) => {
    if (urgency === 'EMERGENCY' || urgency === 'CRISIS') {
      return (
        <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-rose-50 text-rose-700 border border-rose-200">
          <AlertTriangle className="w-3 h-3" /> {urgency}
        </span>
      );
    }
    if (urgency === 'HIGH') {
      return (
        <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-50 text-amber-800 border border-amber-200">
          HIGH PRIORITY
        </span>
      );
    }
    return (
      <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-slate-100 text-slate-700 border border-slate-200">
        {urgency || 'NORMAL'}
      </span>
    );
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'NEW':
        return (
          <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-teal-50 text-teal-800 border border-teal-200">
            NEW
          </span>
        );
      case 'UNDER_REVIEW':
        return (
          <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-50 text-blue-800 border border-blue-200">
            UNDER REVIEW
          </span>
        );
      case 'REVIEWED':
        return (
          <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-800 border border-emerald-200">
            REVIEWED
          </span>
        );
      case 'FOLLOW_UP_REQUIRED':
        return (
          <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-50 text-amber-800 border border-amber-200">
            FOLLOW UP
          </span>
        );
      default:
        return (
          <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-slate-100 text-slate-700 border border-slate-200">
            {status}
          </span>
        );
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 pb-20">
      <div className="max-w-7xl mx-auto p-6 md:p-10 space-y-6">
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
          <div>
            <h1 className="text-2xl md:text-3xl font-bold text-slate-900">
              {t('case_queue_title') || 'Shared Patient Case Queue'}
            </h1>
            <p className="text-slate-600 text-sm mt-1">
              Only assessments where patients opted in to practitioner review are displayed here.
            </p>
          </div>
          <Link href={`/${locale}/practitioner/dashboard`}>
            <Button variant="secondary" size="sm">
              <ArrowLeft className="w-4 h-4 mr-1.5" /> Back to Dashboard
            </Button>
          </Link>
        </div>

        {/* Filter Toolbar */}
        <div className="bg-white border border-slate-200 rounded-2xl p-4 flex flex-wrap gap-4 items-center justify-between shadow-sm">
          <div className="flex flex-wrap gap-4 items-center">
            <div className="flex items-center gap-2">
              <span className="text-xs text-slate-500 uppercase font-semibold">Status:</span>
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="bg-white border border-slate-300 rounded-lg px-3 py-1.5 text-sm text-slate-900 focus:outline-none focus:border-teal-600"
              >
                <option value="ALL">All Statuses</option>
                <option value="NEW">New</option>
                <option value="UNDER_REVIEW">Under Review</option>
                <option value="REVIEWED">Reviewed</option>
                <option value="FOLLOW_UP_REQUIRED">Follow Up Required</option>
                <option value="COMPLETED">Completed</option>
              </select>
            </div>

            <div className="flex items-center gap-2">
              <span className="text-xs text-slate-500 uppercase font-semibold">Urgency:</span>
              <select
                value={urgencyFilter}
                onChange={(e) => setUrgencyFilter(e.target.value)}
                className="bg-white border border-slate-300 rounded-lg px-3 py-1.5 text-sm text-slate-900 focus:outline-none focus:border-teal-600"
              >
                <option value="ALL">All Urgencies</option>
                <option value="EMERGENCY">Emergency</option>
                <option value="HIGH">High</option>
                <option value="NORMAL">Normal</option>
              </select>
            </div>
          </div>
          <span className="text-xs font-semibold text-slate-500">{cases.length} cases found</span>
        </div>

        {/* Cases Table */}
        <div className="bg-white border border-slate-200 rounded-2xl overflow-hidden shadow-sm">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-slate-700">
              <thead className="bg-slate-50 text-xs uppercase tracking-wider text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-6 py-3.5">Case Ref</th>
                  <th className="px-6 py-3.5">Primary Concern</th>
                  <th className="px-6 py-3.5">Urgency</th>
                  <th className="px-6 py-3.5">Assignment</th>
                  <th className="px-6 py-3.5">Status</th>
                  <th className="px-6 py-3.5">Created</th>
                  <th className="px-6 py-3.5 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {loading ? (
                  <tr>
                    <td colSpan={7} className="px-6 py-10 text-center text-slate-500">
                      Loading shared patient assessments...
                    </td>
                  </tr>
                ) : cases.length > 0 ? (
                  cases.map((c) => (
                    <tr key={c.id} className="hover:bg-slate-50 transition-colors">
                      <td className="px-6 py-4 font-mono text-xs text-slate-600">
                        {String(c.id).substring(0, 8)}
                      </td>
                      <td className="px-6 py-4 max-w-xs truncate text-slate-900 font-semibold">
                        {c.primary_concern || 'General consultation'}
                      </td>
                      <td className="px-6 py-4">{getUrgencyBadge(c.urgency)}</td>
                      <td className="px-6 py-4">
                        {c.assigned_practitioner_id ? (
                          <span className="inline-flex items-center gap-1 text-xs font-semibold text-blue-700">
                            <CheckCircle2 className="w-3.5 h-3.5" /> Assigned
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-xs font-semibold text-amber-700">
                            <Clock className="w-3.5 h-3.5" /> Unclaimed
                          </span>
                        )}
                      </td>
                      <td className="px-6 py-4">{getStatusBadge(c.case_status)}</td>
                      <td className="px-6 py-4 text-xs text-slate-500">
                        {new Date(c.created_at).toLocaleDateString()}
                      </td>
                      <td className="px-6 py-4 text-right">
                        <Link
                          href={`/${locale}/practitioner/cases/${c.id}`}
                          className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-teal-700 hover:bg-teal-800 text-white text-xs font-semibold"
                        >
                          Open Case <ArrowRight className="w-3.5 h-3.5" />
                        </Link>
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan={7} className="px-6 py-12 text-center text-slate-500">
                      No opted-in assessments matching the selected filters.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}

export default withAuth(CaseQueuePage);
