import React from 'react';
import { ShieldCheck, Check, X, AlertCircle, BookOpen } from 'lucide-react';
import type { TrustAssessment } from '../types';

interface TrustAssessmentCardProps {
  trust?: TrustAssessment;
}

export const TrustAssessmentCard: React.FC<TrustAssessmentCardProps> = ({ trust }) => {
  if (!trust) return null;

  const {
    trust_score,
    interpretation,
    supporting_evidence,
    negative_evidence,
    unverified_fields,
    methodology,
    limitations,
  } = trust;

  const isAvailable = trust_score !== null;

  return (
    <div className="bg-navy-900 border border-navy-800 rounded-2xl p-6 sm:p-8 shadow-xl text-left space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-navy-800 pb-4">
        <div>
          <h3 className="text-lg font-bold text-white flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-brand-accent" />
            <span>Storefront &amp; Listing Trust Assessment</span>
          </h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Empirical evaluation of verified transparency anchors vs unverified parameters
          </p>
        </div>

        {isAvailable && (
          <div className="flex items-center gap-3 bg-navy-950 px-4 py-2 rounded-xl border border-navy-800">
            <span className="text-xs text-slate-400 font-medium">Trust Score:</span>
            <span className="text-2xl font-extrabold text-brand-accent font-mono">
              {trust_score}
            </span>
            <span className="text-xs text-slate-500 font-mono">/ 100</span>
          </div>
        )}
      </div>

      <p className="text-sm text-slate-200 leading-relaxed font-normal">
        {interpretation}
      </p>

      {/* Grid of Evidence: Supporting, Negative, Unverified */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Supporting */}
        <div className="p-4 rounded-xl bg-navy-950/60 border border-emerald-500/20 space-y-2">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-emerald-400 uppercase tracking-wider">
            <Check className="w-3.5 h-3.5" />
            <span>Verified Anchors ({supporting_evidence.length})</span>
          </div>
          <ul className="text-xs text-slate-300 space-y-1.5">
            {supporting_evidence.map((s, idx) => (
              <li key={idx} className="flex items-start gap-1.5">
                <span className="text-emerald-400 shrink-0 mt-0.5">✓</span>
                <span className="break-words">{s}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* Negative / Cautionary */}
        <div className="p-4 rounded-xl bg-navy-950/60 border border-rose-500/20 space-y-2">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-rose-400 uppercase tracking-wider">
            <X className="w-3.5 h-3.5" />
            <span>Cautionary Signals ({negative_evidence.length})</span>
          </div>
          {negative_evidence.length > 0 ? (
            <ul className="text-xs text-slate-300 space-y-1.5">
              {negative_evidence.map((n, idx) => (
                <li key={idx} className="flex items-start gap-1.5">
                  <span className="text-rose-400 shrink-0 mt-0.5">✕</span>
                  <span className="break-words">{n}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-xs text-slate-500 italic">No critical security flags detected.</p>
          )}
        </div>

        {/* Unverified */}
        <div className="p-4 rounded-xl bg-navy-950/60 border border-navy-700/60 space-y-2">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-400 uppercase tracking-wider">
            <AlertCircle className="w-3.5 h-3.5" />
            <span>Unverified Fields ({unverified_fields.length})</span>
          </div>
          <ul className="text-xs text-slate-400 space-y-1">
            {unverified_fields.map((u, idx) => (
              <li key={idx} className="flex items-start gap-1.5">
                <span className="text-slate-600 shrink-0">•</span>
                <span>{u}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="p-3.5 rounded-xl bg-navy-950/40 border border-navy-800 text-xs text-slate-500 space-y-1">
        <div className="flex items-center gap-1.5 font-semibold text-slate-400">
          <BookOpen className="w-3.5 h-3.5" />
          <span>Methodology &amp; Scope:</span>
        </div>
        <p>{methodology}</p>
        <p className="italic text-slate-500">Limitation: {limitations}</p>
      </div>
    </div>
  );
};
