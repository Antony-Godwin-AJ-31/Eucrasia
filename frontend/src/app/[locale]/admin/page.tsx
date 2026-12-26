'use client';

import React from 'react';
import { useAuthStore } from '@/stores/authStore';

export default function AdminDashboard() {
  const practitioner = useAuthStore(state => state.practitioner);

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-lg shadow p-6">
        <h3 className="text-2xl font-semibold mb-2">Welcome, {practitioner?.name || 'Super Admin'}</h3>
        <p className="text-gray-600">
          You are currently in a highly privileged Super Admin session.
          All actions performed are immutably logged with your identity.
        </p>
      </div>
      
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-white rounded-lg shadow p-6 border-t-4 border-blue-500">
          <h4 className="font-bold text-lg mb-2">System Health</h4>
          <p className="text-3xl font-mono text-green-600">All Systems Operational</p>
        </div>
        
        <div className="bg-white rounded-lg shadow p-6 border-t-4 border-yellow-500">
          <h4 className="font-bold text-lg mb-2">Security Enforcement</h4>
          <p className="text-3xl font-mono text-blue-600">MFA Required</p>
        </div>
        
        <div className="bg-white rounded-lg shadow p-6 border-t-4 border-purple-500">
          <h4 className="font-bold text-lg mb-2">Audit Pipeline</h4>
          <p className="text-3xl font-mono text-purple-600">Append-Only Active</p>
        </div>
      </div>
    </div>
  );
}
