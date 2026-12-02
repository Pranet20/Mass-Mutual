import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { Lock, Mail, AlertCircle, ShieldCheck, UserCheck } from 'lucide-react';

export const LoginModal = ({ onOpenPrivacyPolicy }) => {
  const { login } = useAuth();
  const [activeTab, setActiveTab] = useState('manager'); // 'manager' or 'employee'

  // Manager Credentials State
  const [managerEmail, setManagerEmail] = useState('');
  const [managerPassword, setManagerPassword] = useState('');

  // Employee Credentials State
  const [employeeEmail, setEmployeeEmail] = useState('');
  const [employeePassword, setEmployeePassword] = useState('');

  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleManagerSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const userData = await login(managerEmail, managerPassword, 'manager');
      if (userData && userData.role !== 'manager') {
        throw new Error('Access denied. This is an Employee account. Please sign in via the Employee Sign In tab.');
      }
    } catch (err) {
      setError(err.response?.data?.detail || err.response?.data?.message || err.message || 'Manager authentication failed. Please check credentials.');
    } finally {
      setLoading(false);
    }
  };

  const handleEmployeeSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const userData = await login(employeeEmail, employeePassword, 'employee');
      if (userData && userData.role !== 'employee') {
        throw new Error('Access denied. Manager accounts cannot sign in as Employee. Please sign in via the Manager Sign In tab.');
      }
    } catch (err) {
      setError(err.response?.data?.detail || err.response?.data?.message || err.message || 'Employee authentication failed. Please check credentials.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/80 backdrop-blur-md p-4">
      <div className="w-full max-w-lg bg-white dark:bg-slate-800 rounded-3xl shadow-2xl border border-slate-200 dark:border-slate-700 overflow-hidden transition-all">
        {/* Brand Header */}
        <div className="p-6 bg-gradient-to-r from-blue-700 via-indigo-800 to-slate-900 text-white text-center">
          <div className="w-12 h-12 rounded-2xl bg-white/10 backdrop-blur-md flex items-center justify-center font-bold text-2xl mx-auto mb-2 border border-white/20 shadow-md">
            T
          </div>
          <h2 className="text-2xl font-black">Airline Data Pipeline & Analytics</h2>
          <p className="text-blue-200 text-xs mt-0.5 font-semibold">Travel Desk Team</p>
        </div>

        {/* 3 Dedicated Sign In & Sign Up Tabs */}
        <div className="flex border-b border-slate-200 dark:border-slate-700 bg-slate-100 dark:bg-slate-900">
          <button
            type="button"
            onClick={() => { setActiveTab('manager'); setError(''); }}
            className={`flex-1 py-3 text-[11px] font-bold transition-all flex items-center justify-center gap-1.5 ${
              activeTab === 'manager'
                ? 'text-indigo-600 dark:text-indigo-400 border-b-2 border-indigo-600 dark:border-indigo-400 bg-white dark:bg-slate-800 shadow-sm'
                : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-300'
            }`}
          >
            <ShieldCheck className="w-3.5 h-3.5" />
            <span>Manager Sign In</span>
          </button>
          
          <button
            type="button"
            onClick={() => { setActiveTab('employee'); setError(''); }}
            className={`flex-1 py-3 text-[11px] font-bold transition-all flex items-center justify-center gap-1.5 ${
              activeTab === 'employee'
                ? 'text-emerald-600 dark:text-emerald-400 border-b-2 border-emerald-600 dark:border-emerald-400 bg-white dark:bg-slate-800 shadow-sm'
                : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-300'
            }`}
          >
            <UserCheck className="w-3.5 h-3.5" />
            <span>Employee Sign In</span>
          </button>
        </div>

        {/* Tab Body */}
        <div className="p-6">
          {error && (
            <div className="mb-4 p-3 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 flex-shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {/* TAB 1: MANAGER SIGN IN */}
          {activeTab === 'manager' && (
            <form onSubmit={handleManagerSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase mb-1">
                  Manager Corporate Email
                </label>
                <div className="relative">
                  <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                  <input
                    type="email"
                    required
                    placeholder="manager@travelintelligence.com"
                    value={managerEmail}
                    onChange={(e) => setManagerEmail(e.target.value)}
                    className="w-full pl-9 pr-3 py-2.5 text-xs rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white font-medium"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase mb-1">
                  Manager Password
                </label>
                <div className="relative">
                  <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                  <input
                    type="password"
                    required
                    placeholder="••••••••"
                    value={managerPassword}
                    onChange={(e) => setManagerPassword(e.target.value)}
                    className="w-full pl-9 pr-3 py-2.5 text-xs rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white font-medium"
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full py-3 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-xs transition-all shadow-md flex items-center justify-center gap-2 cursor-pointer"
              >
                {loading ? 'Authenticating Manager...' : 'Sign In as Manager'}
              </button>
            </form>
          )}

          {/* TAB 2: EMPLOYEE SIGN IN */}
          {activeTab === 'employee' && (
            <form onSubmit={handleEmployeeSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase mb-1">
                  Employee Corporate Email
                </label>
                <div className="relative">
                  <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                  <input
                    type="email"
                    required
                    placeholder="employee@travelintelligence.com"
                    value={employeeEmail}
                    onChange={(e) => setEmployeeEmail(e.target.value)}
                    className="w-full pl-9 pr-3 py-2.5 text-xs rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white font-medium"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase mb-1">
                  Employee Password
                </label>
                <div className="relative">
                  <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                  <input
                    type="password"
                    required
                    placeholder="••••••••"
                    value={employeePassword}
                    onChange={(e) => setEmployeePassword(e.target.value)}
                    className="w-full pl-9 pr-3 py-2.5 text-xs rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-white font-medium"
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full py-3 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs transition-all shadow-md flex items-center justify-center gap-2 cursor-pointer"
              >
                {loading ? 'Authenticating Employee...' : 'Sign In as Employee'}
              </button>
            </form>
          )}
        </div>

        {onOpenPrivacyPolicy && (
          <div className="py-3 px-6 bg-slate-950/40 border-t border-slate-800 text-center">
            <button
              type="button"
              onClick={onOpenPrivacyPolicy}
              className="text-[11px] text-slate-400 hover:text-indigo-400 transition-colors underline"
            >
              Airline Data Governance & Privacy Policy
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
