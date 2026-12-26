import React from 'react';
import Link from 'next/link';

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen flex flex-col md:flex-row bg-gray-50">
      {/* Sidebar */}
      <aside className="w-full md:w-64 bg-slate-900 text-white min-h-screen">
        <div className="p-4 border-b border-slate-700">
          <h1 className="text-xl font-bold tracking-wider">Eucrasia Admin</h1>
          <p className="text-xs text-red-400 font-mono mt-1">SUPER ADMIN</p>
        </div>
        <nav className="p-4 space-y-2">
          <Link href="/admin" className="block p-2 hover:bg-slate-800 rounded">
            Dashboard
          </Link>
          <Link href="/admin/users" className="block p-2 hover:bg-slate-800 rounded">
            Users & Roles
          </Link>
          <Link href="/admin/audit" className="block p-2 hover:bg-slate-800 rounded">
            Audit Logs
          </Link>
          <Link href="/admin/config" className="block p-2 hover:bg-slate-800 rounded">
            System Config
          </Link>
        </nav>
      </aside>

      {/* Main Content */}
      <main className="flex-1 overflow-x-hidden">
        {/* Topbar */}
        <header className="bg-white shadow-sm p-4 flex justify-between items-center">
          <h2 className="text-lg font-semibold text-gray-800">Platform Administration</h2>
          <div className="flex items-center space-x-4">
            <span className="text-sm font-medium text-red-600 border border-red-200 bg-red-50 px-2 py-1 rounded">
              High Privilege Session
            </span>
          </div>
        </header>
        <div className="p-6">
          {children}
        </div>
      </main>
    </div>
  );
}
