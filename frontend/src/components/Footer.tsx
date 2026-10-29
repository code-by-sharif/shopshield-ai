import React from 'react';
import { Shield, Code } from 'lucide-react';

export const Footer: React.FC = () => {
  return (
    <footer className="border-t border-navy-800 bg-navy-950 py-10 px-4 sm:px-6 lg:px-8 text-center text-xs text-slate-500 space-y-4">
      <div className="flex items-center justify-center gap-2 text-slate-400">
        <Shield className="w-4 h-4 text-brand-accent" />
        <span className="font-semibold text-slate-300">ShopShield AI</span>
        <span>•</span>
        <span>College Minor Project</span>
      </div>

      <p className="max-w-xl mx-auto text-slate-500 leading-relaxed">
        AI-Powered Product Trust &amp; Purchase Risk Assessment System. Built with React, Vite, TypeScript, Tailwind CSS, FastAPI, and deterministic heuristic evaluation.
      </p>

      <div className="pt-2 flex items-center justify-center gap-4 text-slate-400 text-xs">
        <span className="flex items-center gap-1">
          <Code className="w-3.5 h-3.5" />
          <span>Rule-Based MVP v1.0</span>
        </span>
        <span>•</span>
        <span>Zero Synthetic Data Policy</span>
        <span>•</span>
        <span>SSRF &amp; IP Protection Active</span>
      </div>
    </footer>
  );
};
