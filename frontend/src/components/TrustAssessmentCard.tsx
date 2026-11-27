import React from 'react';
import {
  ShieldCheck,
  Check,
  X,
  AlertCircle,
  BookOpen,
  ShieldAlert,
} from 'lucide-react';
import type { TrustAssessment } from '../types';

interface TrustAssessmentCardProps {
  trust?: TrustAssessment;
}

export const TrustAssessmentCard: React.FC<TrustAssessmentCardProps> = ({
  trust,
}) => {
  if (!trust) return null;

  const {
    trust_score,
    status,
    interpretation,
    supporting_evidence,
    negative_evidence,
    unverified_fields,
    methodology,
    limitations,
  } = trust;

  // Never display a numerical trust score unless independent verification
  // is explicitly confirmed by the backend.
  const isIndependentlyVerified =
    trust_score !== null &&
    status === 'INDEPENDENTLY_VERIFIED';

  return (
    <div className="bg-navy-900 border border-navy-800 rounded-2xl p-6 sm:p-8 shadow-xl text-left space-y-6">

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-navy-800 pb-4">
        <div>
          <h3 className="text-lg font-bold text-white flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-brand-accent" />
            <span>Storefront &amp; Listing Assessment</span>
          </h3>

          <p className="text-xs text-slate-400 mt-0.5">
            Evaluation of available listing information and independently
            verified evidence.
          </p>
        </div>

        {isIndependentlyVerified ? (
          <div className="flex items-center gap-3 bg-navy-950 px-4 py-2 rounded-xl border border-emerald-500/30">
            <span className="text-xs text-slate-400 font-medium">
              Verified Trust Score:
            </span>

            <span className="text-2xl font-extrabold text-emerald-400 font-mono">
              {trust_score}
            </span>

            <span className="text-xs text-slate-500 font-mono">
              / 100
            </span>
          </div>
        ) : (
          <div className="flex items-center gap-2 bg-amber-500/10 px-4 py-2 rounded-xl border border-amber-500/30">
            <AlertCircle className="w-4 h-4 text-amber-400" />

            <span className="text-xs font-semibold text-amber-400">
              Merchant Not Independently Verified
            </span>
          </div>
        )}
      </div>

      {/* Interpretation */}
      <div className="space-y-2">
        <p className="text-sm text-slate-200 leading-relaxed font-normal">
          {interpretation}
        </p>

        {!isIndependentlyVerified && (
          <div className="p-3 rounded-lg bg-amber-500/5 border border-amber-500/20">
            <p className="text-xs text-amber-300 leading-relaxed">
              A numerical trust score is unavailable because independent
              merchant verification has not been established. Information
              extracted from a product listing does not independently
              prove that a seller, product, or store is trustworthy.
            </p>
          </div>
        )}
      </div>

      {/* Evidence Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">

        {/* Information found on listing */}
        <div className="p-4 rounded-xl bg-navy-950/60 border border-emerald-500/20 space-y-2">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-emerald-400 uppercase tracking-wider">
            <Check className="w-3.5 h-3.5" />

            <span>
              Listing Information ({supporting_evidence.length})
            </span>
          </div>

          {supporting_evidence.length > 0 ? (
            <ul className="text-xs text-slate-300 space-y-1.5">
              {supporting_evidence.map((item, idx) => (
                <li key={idx} className="flex items-start gap-1.5">
                  <span className="text-emerald-400 shrink-0 mt-0.5">
                    •
                  </span>

                  <span className="break-words">
                    {item}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-xs text-slate-500 italic">
              No supporting listing information was extracted.
            </p>
          )}
        </div>

        {/* Cautionary indicators */}
        <div className="p-4 rounded-xl bg-navy-950/60 border border-rose-500/20 space-y-2">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-rose-400 uppercase tracking-wider">
            <X className="w-3.5 h-3.5" />

            <span>
              Cautionary Indicators ({negative_evidence.length})
            </span>
          </div>

          {negative_evidence.length > 0 ? (
            <ul className="text-xs text-slate-300 space-y-1.5">
              {negative_evidence.map((item, idx) => (
                <li key={idx} className="flex items-start gap-1.5">
                  <span className="text-rose-400 shrink-0 mt-0.5">
                    ✕
                  </span>

                  <span className="break-words">
                    {item}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-xs text-slate-500 italic">
              No cautionary indicators were detected in the available
              assessment data. This does not establish that the seller
              is safe.
            </p>
          )}
        </div>

        {/* Unverified information */}
        <div className="p-4 rounded-xl bg-navy-950/60 border border-navy-700/60 space-y-2">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-400 uppercase tracking-wider">
            <AlertCircle className="w-3.5 h-3.5" />

            <span>
              Unverified Information ({unverified_fields.length})
            </span>
          </div>

          {unverified_fields.length > 0 ? (
            <ul className="text-xs text-slate-400 space-y-1">
              {unverified_fields.map((item, idx) => (
                <li key={idx} className="flex items-start gap-1.5">
                  <span className="text-slate-600 shrink-0">
                    •
                  </span>

                  <span className="break-words">
                    {item}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-xs text-slate-500 italic">
              No additional unverified fields were reported.
            </p>
          )}
        </div>
      </div>

      {/* Methodology and limitations */}
      <div className="p-3.5 rounded-xl bg-navy-950/40 border border-navy-800 text-xs text-slate-500 space-y-2">

        <div className="flex items-center gap-1.5 font-semibold text-slate-400">
          <BookOpen className="w-3.5 h-3.5" />

          <span>
            Methodology &amp; Scope
          </span>
        </div>

        <p>
          {methodology}
        </p>

        <p className="italic text-slate-500">
          Limitations: {limitations}
        </p>

        <div className="pt-2 border-t border-navy-800 flex items-start gap-2">
          <ShieldAlert className="w-4 h-4 text-amber-400 shrink-0" />

          <p className="text-slate-400 leading-relaxed">
            ShopShield AI evaluates available evidence. It does not
            guarantee product authenticity, seller legitimacy, delivery,
            or transaction safety.
          </p>
        </div>
      </div>
    </div>
  );
};