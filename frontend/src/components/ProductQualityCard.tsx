import React from 'react';
import { Layers, ShieldCheck, AlertCircle, Wrench } from 'lucide-react';
import type { ProductQualityAssessment } from '../types';

interface ProductQualityCardProps {
  quality?: ProductQualityAssessment;
}

export const ProductQualityCard: React.FC<ProductQualityCardProps> = ({ quality }) => {
  if (!quality) return null;

  const { summary, materials, warranty, specifications, distinction_note } = quality;

  const hasSpecs = specifications && specifications.length > 0;

  return (
    <div className="bg-navy-900 border border-navy-800 rounded-2xl p-6 sm:p-8 shadow-xl text-left space-y-6">
      <div className="border-b border-navy-800 pb-4">
        <h3 className="text-lg font-bold text-white flex items-center gap-2">
          <Layers className="w-5 h-5 text-brand-accent" />
          <span>Product Quality &amp; Technical Specifications</span>
        </h3>
        <p className="text-xs text-slate-400 mt-0.5">
          Metadata analysis of declared specifications, materials, and warranty
        </p>
      </div>

      <div className="text-xs sm:text-sm text-slate-200">
        <p>{summary}</p>
      </div>

      {/* Materials & Warranty Pills */}
      <div className="flex flex-wrap gap-3">
        {warranty && (
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-xs text-emerald-400 font-medium">
            <ShieldCheck className="w-4 h-4 shrink-0" />
            <span>Declared Warranty: {warranty}</span>
          </div>
        )}
        {materials && (
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-navy-950 border border-navy-800 text-xs text-slate-300 font-medium">
            <Wrench className="w-4 h-4 text-brand-accent shrink-0" />
            <span>Primary Material: {materials}</span>
          </div>
        )}
      </div>

      {/* Specifications Grid */}
      {hasSpecs && (
        <div className="space-y-3">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Declared Specifications
          </h4>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 font-mono text-xs">
            {specifications.map((spec, idx) => (
              <div
                key={idx}
                className="p-3 rounded-xl bg-navy-950/70 border border-navy-800/80 flex flex-col justify-between"
              >
                <span className="text-slate-400 text-[11px] font-sans truncate">{spec.name}</span>
                <span className="text-slate-100 font-medium truncate mt-1">{spec.value}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Distinction Note */}
      <div className="flex items-start gap-2.5 text-xs text-slate-500 bg-navy-950/40 p-3.5 rounded-xl border border-navy-800/60">
        <AlertCircle className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
        <p className="leading-relaxed">{distinction_note}</p>
      </div>
    </div>
  );
};
