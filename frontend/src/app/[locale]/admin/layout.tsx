'use client';

import React from 'react';
import RequireSuperAdmin from '../../../components/admin/RequireSuperAdmin';
import AdminLayout from '../../../components/admin/AdminLayout';

export default function AdminRootLayout({ children }: { children: React.ReactNode }) {
  return (
    <RequireSuperAdmin>
      <AdminLayout>
        {children}
      </AdminLayout>
    </RequireSuperAdmin>
  );
}
