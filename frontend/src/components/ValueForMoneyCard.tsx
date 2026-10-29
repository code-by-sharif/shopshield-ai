import React from 'react';
import { Tag, HelpCircle, AlertCircle } from 'lucide-react';
import type { ValueForMoneyAssessment } from '../types';

interface ValueForMoneyCardProps {
  valueAssessment?: ValueForMoneyAssessment;
}

export const ValueForMoneyCard: React.FC<ValueForMoneyCardProps> = ({ valueAssessment }) => {
  if (!valueAssessment) return null;

  const { summary, explanation, listed_price_text } = valueAssessment;

  return (
    <div className="bg-navy-900 border border-navy-800 rounded-2xl p-6 sm:p-8 shadow-xl text-left space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-navy-800 pb-4">
        <div>
          <h3 className="text-lg font-bold text-white flex items-center gap-2">
            <Tag className="w-5 h-5 text-brand-accent" />
            <span>Value for Money &amp; Price Competitiveness</span>
          </h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Cross-retailer benchmark comparison and price transparency audit
          </p>
        </div>

        {listed_price_text && (
          <div className="bg-navy-950 px-4 py-2 rounded-xl border border-navy-800 text-xs font-mono">
            <span className="text-slate-400">Current Listing: </span>
            <span className="text-white font-bold">{listed_price_text}</span>
          </div>
        )}
      </div>

      <div className="p-5 rounded-xl bg-navy-950/70 border border-navy-800 space-y-3">
        <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded text-xs font-semibold bg-amber-500/10 text-amber-400 border border-amber-500/20">
          <HelpCircle className="w-3.5 h-3.5" />
          <span>Evaluation Status: {summary}</span>
        </div>
        <p className="text-xs sm:text-sm text-slate-300 leading-relaxed">
          {explanation}
        </p>
      </div>

      <div className="flex items-start gap-2.5 text-xs text-slate-500 bg-navy-950/40 p-3.5 rounded-xl border border-navy-800/60">
        <AlertCircle className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
        <p className="leading-relaxed">
          <strong className="text-slate-400">Data Integrity Policy: </strong>
          ShopShield AI never displays fabricated competitor comparison charts, hypothetical price drops, or speculative market averages.
        </p>
      </div>
    </div>
  );
};
