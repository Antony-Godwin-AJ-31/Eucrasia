'use client';

import React, { useEffect, useState } from 'react';
import { useAdminStore } from '@/stores/adminStore';

export default function ConfigPage() {
  const { systemConfigs, isLoading, error, fetchSystemConfigs, updateSystemConfig } = useAdminStore();
  const [editingKey, setEditingKey] = useState<string | null>(null);
  const [editValue, setEditValue] = useState('');

  useEffect(() => {
    fetchSystemConfigs();
  }, [fetchSystemConfigs]);

  const handleEdit = (config: any) => {
    setEditingKey(config.config_key);
    setEditValue(JSON.stringify(config.config_value, null, 2));
  };

  const handleSave = async (key: string) => {
    try {
      const parsedValue = JSON.parse(editValue);
      await updateSystemConfig(key, parsedValue);
      setEditingKey(null);
    } catch (err) {
      alert('Invalid JSON or save failed');
    }
  };

  if (isLoading) return <div>Loading configs...</div>;
  if (error) return <div className="text-red-500">{error}</div>;

  return (
    <div className="bg-white rounded-lg shadow">
      <div className="px-6 py-4 border-b border-gray-200">
        <h3 className="text-lg font-semibold">System Configuration</h3>
      </div>
      <div className="p-6">
        <table className="min-w-full divide-y divide-gray-200">
          <thead>
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Key</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Value</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-200">
            {systemConfigs.map((config) => (
              <tr key={config.id}>
                <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                  {config.config_key}
                </td>
                <td className="px-6 py-4 text-sm text-gray-500">
                  {editingKey === config.config_key ? (
                    <textarea 
                      className="w-full border rounded p-2 text-xs font-mono"
                      rows={4}
                      value={editValue}
                      onChange={(e) => setEditValue(e.target.value)}
                    />
                  ) : (
                    <pre className="text-xs bg-gray-50 p-2 rounded">
                      {JSON.stringify(config.config_value, null, 2)}
                    </pre>
                  )}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">
                  {editingKey === config.config_key ? (
                    <div className="space-x-2">
                      <button onClick={() => handleSave(config.config_key)} className="text-blue-600 hover:text-blue-900">Save</button>
                      <button onClick={() => setEditingKey(null)} className="text-gray-600 hover:text-gray-900">Cancel</button>
                    </div>
                  ) : (
                    <button onClick={() => handleEdit(config)} className="text-blue-600 hover:text-blue-900">Edit</button>
                  )}
                </td>
              </tr>
            ))}
            {systemConfigs.length === 0 && (
              <tr>
                <td colSpan={3} className="px-6 py-4 text-center text-gray-500">No configs found</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
