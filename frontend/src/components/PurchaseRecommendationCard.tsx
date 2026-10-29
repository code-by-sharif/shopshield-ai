import React from 'react';
import { CheckCircle2, AlertTriangle, AlertOctagon, HelpCircle } from 'lucide-react';
import type { DecisionRecommendation } from '../types';

interface PurchaseRecommendationCardProps {
  recommendation?: DecisionRecommendation;
}

export const PurchaseRecommendationCard: React.FC<PurchaseRecommendationCardProps> = ({
  recommendation,
}) => {
  if (!recommendation) return null;

  const { verdict, headline, explanation, supporting_reasons, unresolved_concerns } =
    recommendation;

  const getConfig = () => {
    switch (verdict) {
      case 'BUY':
        return {
          icon: CheckCircle2,
          border: 'border-emerald-500/40',
          bg: 'bg-emerald-950/20',
          badgeBg: 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40',
          glow: 'shadow-emerald-500/10',
          titleColor: 'text-emerald-400',
          label: 'BUY RECOMMENDED',
        };
      case 'BUY_WITH_CAUTION':
        return {
          icon: AlertTriangle,
          border: 'border-amber-500/40',
          bg: 'bg-amber-950/20',
          badgeBg: 'bg-amber-500/20 text-amber-300 border-amber-500/40',
          glow: 'shadow-amber-500/10',
          titleColor: 'text-amber-400',
          label: 'BUY WITH CAUTION',
        };
      case 'AVOID':
        return {
          icon: AlertOctagon,
          border: 'border-rose-500/50',
          bg: 'bg-rose-950/30',
          badgeBg: 'bg-rose-500/20 text-rose-300 border-rose-500/40',
          glow: 'shadow-rose-500/10',
          titleColor: 'text-rose-400',
          label: 'AVOID PURCHASE',
        };
      default:
        return {
          icon: HelpCircle,
          border: 'border-slate-700',
          bg: 'bg-navy-900',
          badgeBg: 'bg-slate-800 text-slate-300 border-slate-700',
          glow: 'shadow-none',
          titleColor: 'text-slate-200',
          label: 'INSUFFICIENT INFORMATION',
        };
    }
  };

  const config = getConfig();
  const IconComp = config.icon;

  return (
    <div
      className={`rounded-2xl border-2 ${config.border} ${config.bg} p-6 sm:p-8 shadow-2xl ${config.glow} transition text-left space-y-6 relative overflow-hidden`}
    >
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-navy-800/80 pb-6">
        <div className="flex items-center gap-4">
          <div
            className={`w-14 h-14 rounded-2xl flex items-center justify-center border shrink-0 ${config.badgeBg}`}
          >
            <IconComp className={`w-8 h-8 ${config.titleColor}`} />
          </div>
          <div>
            <span
              className={`text-xs font-mono font-bold tracking-wider px-2.5 py-0.5 rounded border uppercase ${config.badgeBg}`}
            >
              {config.label}
            </span>
            <h2 className="text-xl sm:text-2xl font-extrabold text-white tracking-tight mt-1">
              {headline}
            </h2>
          </div>
        </div>

        <div className="text-xs font-mono text-slate-400 bg-navy-950 px-3 py-1.5 rounded-lg border border-navy-800 self-start sm:self-auto">
          Decision Assistant Engine v2.0
        </div>
      </div>

      <p className="text-sm sm:text-base text-slate-200 leading-relaxed font-normal">
        {explanation}
      </p>

      {/* Two columns: Supporting Evidence vs Unresolved Concerns */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 pt-2">
        {supporting_reasons && supporting_reasons.length > 0 && (
          <div className="p-4 rounded-xl bg-navy-950/70 border border-navy-800 space-y-3">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-emerald-400">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>Supporting Findings &amp; Trust Anchors</span>
            </div>
            <ul className="space-y-2 text-xs text-slate-300">
              {supporting_reasons.map((r, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <span className="text-emerald-400 font-bold shrink-0 mt-0.5">•</span>
                  <span>{r}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {unresolved_concerns && unresolved_concerns.length > 0 && (
          <div className="p-4 rounded-xl bg-navy-950/70 border border-navy-800 space-y-3">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-amber-400">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>Unresolved Concerns &amp; Precautions</span>
            </div>
            <ul className="space-y-2 text-xs text-slate-300">
              {unresolved_concerns.map((c, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <span className="text-amber-400 font-bold shrink-0 mt-0.5">•</span>
                  <span>{c}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
};
