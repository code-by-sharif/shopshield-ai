import React from 'react';
import { Store, Globe, Shield } from 'lucide-react';
import type { SellerAssessment } from '../types';

interface SellerAssessmentCardProps {
  sellerAssessment?: SellerAssessment;
}

export const SellerAssessmentCard: React.FC<SellerAssessmentCardProps> = ({
  sellerAssessment,
}) => {
  if (!sellerAssessment) return null;

  const {
    marketplace_host,
    seller_name,
    seller_type,
    identity_status,
    summary,
    distinction_note,
  } = sellerAssessment;

  const isDeclared = identity_status === 'VERIFIED_DECLARED';

  return (
    <div className="bg-navy-900 border border-navy-800 rounded-2xl p-6 sm:p-8 shadow-xl text-left space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-navy-800 pb-4">
        <div>
          <h3 className="text-lg font-bold text-white flex items-center gap-2">
            <Store className="w-5 h-5 text-brand-accent" />
            <span>Seller &amp; Marketplace Assessment</span>
          </h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Platform infrastructure vs merchant counterparty identity verification
          </p>
        </div>

        <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-xl text-xs font-mono bg-navy-950 border border-navy-800">
          <Globe className="w-3.5 h-3.5 text-brand-accent" />
          <span className="text-slate-300">{marketplace_host}</span>
        </div>
      </div>

      <div className="p-5 rounded-xl bg-navy-950/70 border border-navy-800 space-y-3">
        <div className="flex flex-wrap items-center gap-2">
          <span
            className={`text-[11px] font-bold px-2.5 py-0.5 rounded border uppercase ${
              isDeclared
                ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20'
                : 'bg-amber-500/10 text-amber-400 border-amber-500/20'
            }`}
          >
            {isDeclared ? 'Merchant Identity Declared' : 'Unspecified Merchant'}
          </span>
          <span className="text-xs text-slate-400 font-mono">
            Type: {seller_type.replace(/_/g, ' ')}
          </span>
        </div>

        <h4 className="text-sm font-semibold text-white">{summary}</h4>

        {seller_name && (
          <div className="text-xs text-slate-300 font-mono">
            Identified Entity: <strong className="text-brand-accent">{seller_name}</strong>
          </div>
        )}
      </div>

      <div className="flex items-start gap-2.5 text-xs text-slate-500 bg-navy-950/40 p-3.5 rounded-xl border border-navy-800/60">
        <Shield className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
        <p className="leading-relaxed">{distinction_note}</p>
      </div>
    </div>
  );
};
