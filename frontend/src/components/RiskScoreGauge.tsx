import React from 'react';
import {
  ShieldCheck,
  AlertTriangle,
  ShieldAlert,
  HelpCircle,
} from 'lucide-react';
import type { RiskCategory } from '../types';

interface RiskScoreGaugeProps {
  hasSufficientEvidence: boolean;
  score: number | null;
  category: RiskCategory;
  summary: string;
}

export const RiskScoreGauge: React.FC<RiskScoreGaugeProps> = ({
  hasSufficientEvidence,
  score,
  category,
  summary,
}) => {
  // Do not generate or display a score when listing evidence is insufficient.
  if (!hasSufficientEvidence || score === null) {
    return (
      <div className="bg-navy-900 border border-amber-500/30 rounded-2xl p-6 sm:p-8 shadow-xl">
        <div className="flex items-start gap-4">
          <div className="w-12 h-12 rounded-xl bg-amber-500/10 border border-amber-500/20 flex items-center justify-center shrink-0">
            <HelpCircle className="w-6 h-6 text-amber-400" />
          </div>

          <div className="space-y-2 text-left">
            <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded text-xs font-semibold uppercase bg-amber-500/10 text-amber-400 border border-amber-500/20">
              Evaluation Status: Insufficient Evidence
            </div>

            <h3 className="text-lg font-bold text-white">
              No Risk Index Generated
            </h3>

            <p className="text-sm text-slate-300 leading-relaxed">
              {summary}
            </p>

            <div className="pt-2 text-xs text-slate-400 border-t border-navy-800">
              <span className="font-semibold text-slate-300">
                Transparency Policy:{' '}
              </span>
              ShopShield AI does not generate speculative risk scores when
              the available product-listing evidence is insufficient.
              Missing information is treated as uncertainty, not automatic
              proof of fraud.
            </div>
          </div>
        </div>
      </div>
    );
  }

  // These categories represent detected indicators, not guaranteed safety.
  const isLow = category === 'LOW_RISK';
  const isMed = category === 'MEDIUM_RISK';

  const badgeConfig = isLow
    ? {
        border: 'border-emerald-500/30',
        bg: 'bg-emerald-500/10',
        text: 'text-emerald-400',
        bar: 'bg-emerald-500',
        label: 'Few Detected Indicators',
        icon: ShieldCheck,
      }
    : isMed
    ? {
        border: 'border-amber-500/30',
        bg: 'bg-amber-500/10',
        text: 'text-amber-400',
        bar: 'bg-amber-500',
        label: 'Some Detected Indicators',
        icon: AlertTriangle,
      }
    : {
        border: 'border-rose-500/30',
        bg: 'bg-rose-500/10',
        text: 'text-rose-400',
        bar: 'bg-rose-500',
        label: 'Elevated Detected Indicators',
        icon: ShieldAlert,
      };

  const IconComponent = badgeConfig.icon;

  // Keep the displayed value within the valid 0-100 range.
  const normalizedScore = Math.min(100, Math.max(0, score));

  return (
    <div
      className={`bg-navy-900 border ${badgeConfig.border} rounded-2xl p-6 sm:p-8 shadow-xl relative overflow-hidden`}
    >
      <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-6">

        {/* Left: Observed Risk Index */}
        <div className="flex items-center gap-5">
          <div
            className={`w-16 h-16 rounded-2xl ${badgeConfig.bg} border ${badgeConfig.border} flex items-center justify-center shrink-0`}
          >
            <IconComponent className={`w-8 h-8 ${badgeConfig.text}`} />
          </div>

          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span
                className={`px-2.5 py-0.5 rounded text-xs font-bold uppercase tracking-wider ${badgeConfig.bg} ${badgeConfig.text} border ${badgeConfig.border}`}
              >
                {badgeConfig.label}
              </span>

              <span className="text-xs text-slate-400">
                Rule-Based Assessment
              </span>
            </div>

            <div className="flex items-baseline gap-2 mt-1">
              <span className="text-4xl font-extrabold text-white font-mono">
                {normalizedScore}
              </span>

              <span className="text-slate-400 text-sm font-mono">
                / 100 Observed Risk Index
              </span>
            </div>
          </div>
        </div>

        {/* Right: Score Visualization */}
        <div className="w-full md:w-72 space-y-2">
          <div className="flex justify-between text-xs text-slate-400 font-medium">
            <span className="text-emerald-400">0</span>
            <span className="text-amber-400">30–60</span>
            <span className="text-rose-400">100</span>
          </div>

          <div className="w-full h-3 bg-navy-950 rounded-full overflow-hidden border border-navy-800">
            <div
              className={`h-full ${badgeConfig.bar} transition-all duration-700 rounded-full`}
              style={{ width: `${Math.max(4, normalizedScore)}%` }}
            />
          </div>

          <div className="text-[11px] text-slate-500 text-right">
            Fewer detected indicators does not guarantee safety.
          </div>
        </div>
      </div>

      {/* Summary */}
      <div className="mt-6 pt-6 border-t border-navy-800 text-left">
        <p className="text-sm text-slate-200 leading-relaxed">
          {summary}
        </p>

        <div className="mt-3 p-3 rounded-lg bg-navy-950/70 border border-navy-800">
          <p className="text-xs text-slate-400 leading-relaxed">
            <span className="font-semibold text-slate-300">
              Important:
            </span>{' '}
            This index reflects risk indicators detected from the available
            information. It is not a probability of fraud, an independent
            merchant trust score, or a guarantee that a product or seller
            is safe.
          </p>
        </div>
      </div>
    </div>
  );
};