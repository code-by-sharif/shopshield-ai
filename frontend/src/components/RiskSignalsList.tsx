import React from 'react';
import { CheckCircle2, AlertTriangle, AlertOctagon, Info, Shield } from 'lucide-react';
import type { RiskSignal } from '../types';

interface RiskSignalsListProps {
  signals: RiskSignal[];
}

export const RiskSignalsList: React.FC<RiskSignalsListProps> = ({ signals }) => {
  if (!signals || signals.length === 0) {
    return null;
  }

  const getOutcomeStyle = (outcome: string) => {
    switch (outcome) {
      case 'PASS':
        return {
          icon: CheckCircle2,
          border: 'border-emerald-500/20',
          bg: 'bg-emerald-500/5',
          text: 'text-emerald-400',
          badge: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
          label: 'VERIFIED',
        };
      case 'WARNING':
        return {
          icon: AlertTriangle,
          border: 'border-amber-500/30',
          bg: 'bg-amber-500/5',
          text: 'text-amber-400',
          badge: 'bg-amber-500/10 text-amber-400 border-amber-500/20',
          label: 'ATTENTION',
        };
      case 'DANGER':
        return {
          icon: AlertOctagon,
          border: 'border-rose-500/30',
          bg: 'bg-rose-500/5',
          text: 'text-rose-400',
          badge: 'bg-rose-500/10 text-rose-400 border-rose-500/20',
          label: 'ELEVATED RISK',
        };
      default:
        return {
          icon: Info,
          border: 'border-blue-500/20',
          bg: 'bg-blue-500/5',
          text: 'text-blue-400',
          badge: 'bg-blue-500/10 text-blue-400 border-blue-500/20',
          label: 'INFORMATIONAL',
        };
    }
  };

  return (
    <div className="bg-navy-900 border border-navy-800 rounded-2xl p-6 sm:p-8 shadow-xl space-y-6">
      <div className="flex items-center justify-between border-b border-navy-800 pb-4">
        <div>
          <h3 className="text-lg font-bold text-white flex items-center gap-2">
            <Shield className="w-5 h-5 text-brand-accent" />
            <span>Evaluated Risk Signals &amp; Evidence</span>
          </h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Individual heuristic evaluations with empirical evidence and explicit technical limitations
          </p>
        </div>
        <span className="text-xs font-mono px-2.5 py-1 rounded bg-navy-800 text-slate-300 border border-navy-700">
          {signals.length} Signals
        </span>
      </div>

      <div className="space-y-4">
        {signals.map((sig) => {
          const style = getOutcomeStyle(sig.outcome);
          const IconComp = style.icon;

          return (
            <div
              key={sig.signal_id}
              className={`rounded-xl border ${style.border} ${style.bg} p-4 sm:p-5 text-left transition hover:border-navy-700`}
            >
              <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                <div className="flex items-center gap-2">
                  <IconComp className={`w-4 h-4 ${style.text} shrink-0`} />
                  <span className="font-bold text-sm sm:text-base text-white">
                    {sig.signal_name}
                  </span>
                  <span className="text-[10px] font-mono text-slate-400 px-1.5 py-0.5 rounded bg-navy-950 border border-navy-800">
                    {sig.signal_id}
                  </span>
                </div>

                <div className="flex items-center gap-2">
                  <span className={`text-[10px] font-bold px-2 py-0.5 rounded border ${style.badge}`}>
                    {style.label}
                  </span>
                  <span
                    className={`text-xs font-mono font-semibold px-2 py-0.5 rounded ${
                      sig.score_impact < 0
                        ? 'text-emerald-400 bg-emerald-500/10'
                        : sig.score_impact > 0
                        ? 'text-rose-400 bg-rose-500/10'
                        : 'text-slate-400 bg-slate-800'
                    }`}
                  >
                    {sig.score_impact > 0 ? `+${sig.score_impact}` : `${sig.score_impact}`} pts
                  </span>
                </div>
              </div>

              {/* Evidence */}
              <div className="my-2.5 p-2.5 rounded-lg bg-navy-950/80 border border-navy-800/80 text-xs">
                <span className="text-slate-400 font-semibold block mb-0.5">Supporting Evidence:</span>
                <span className="text-slate-200 font-mono break-all">{sig.evidence}</span>
              </div>

              {/* Explanation */}
              <p className="text-xs sm:text-sm text-slate-300 leading-relaxed mb-3">
                {sig.explanation}
              </p>

              {/* Metadata footer: Source & Limitations */}
              <div className="pt-2 border-t border-navy-800/60 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-[11px] text-slate-400">
                <div>
                  <span className="text-slate-500">Source: </span>
                  <span className="text-slate-300 font-medium">{sig.data_source}</span>
                </div>
                <div className="italic text-slate-500 sm:max-w-md text-right">
                  <span>Limitation: {sig.limitations}</span>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
