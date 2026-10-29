import React, { useEffect, useState } from 'react';
import { Shield, ShieldCheck, Activity } from 'lucide-react';
import { checkBackendHealth } from '../services/api';

interface NavbarProps {
  onReset: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({ onReset }) => {
  const [isBackendHealthy, setIsBackendHealthy] = useState<boolean | null>(null);

  useEffect(() => {
    checkBackendHealth().then((status) => setIsBackendHealthy(status));
    const interval = setInterval(() => {
      checkBackendHealth().then((status) => setIsBackendHealthy(status));
    }, 30000);
    return () => clearInterval(interval);
  }, []);

  return (
    <header className="border-b border-navy-800 bg-navy-900/90 backdrop-blur sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        <button
          onClick={onReset}
          className="flex items-center gap-3 group focus:outline-none focus:ring-2 focus:ring-brand-500 rounded-lg p-1 text-left"
          aria-label="ShopShield AI Home"
        >
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-brand-600 to-blue-800 flex items-center justify-center shadow-lg shadow-brand-500/10 border border-brand-500/20 group-hover:border-brand-500/40 transition">
            <Shield className="w-5 h-5 text-white" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-bold text-lg text-slate-100 tracking-tight">
                ShopShield <span className="text-brand-accent">AI</span>
              </span>
              <span className="text-[10px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded bg-brand-500/10 text-brand-accent border border-brand-500/20">
                Academic MVP
              </span>
            </div>
            <p className="text-xs text-slate-400 hidden sm:block">
              Product Trust & Purchase Risk Assessment
            </p>
          </div>
        </button>

        <div className="flex items-center gap-4">
          <div
            className="flex items-center gap-2 px-3 py-1 rounded-full text-xs font-medium bg-navy-850 border border-navy-700/60"
            title={isBackendHealthy ? 'API Backend Connected' : isBackendHealthy === false ? 'API Backend Disconnected' : 'Checking API...'}
          >
            <Activity className="w-3.5 h-3.5 text-slate-400" />
            <span className="hidden sm:inline text-slate-400">Core Engine:</span>
            <span className="flex items-center gap-1.5">
              <span
                className={`w-2 h-2 rounded-full ${
                  isBackendHealthy === true
                    ? 'bg-emerald-400 animate-pulse'
                    : isBackendHealthy === false
                    ? 'bg-rose-500'
                    : 'bg-amber-400'
                }`}
              />
              <span className={isBackendHealthy ? 'text-emerald-400' : 'text-slate-300'}>
                {isBackendHealthy === true ? 'Active' : isBackendHealthy === false ? 'Offline' : 'Connecting'}
              </span>
            </span>
          </div>

          <div className="hidden md:flex items-center gap-1.5 text-xs text-slate-400 border-l border-navy-800 pl-4">
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
            <span>Deterministic Rule-Based Assessment</span>
          </div>
        </div>
      </div>
    </header>
  );
};
