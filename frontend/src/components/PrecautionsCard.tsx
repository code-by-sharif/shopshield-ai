import React from 'react';
import { ShieldAlert, AlertTriangle, Info, CheckCircle2 } from 'lucide-react';
import type { Precaution } from '../types';

interface PrecautionsCardProps {
  precautions: Precaution[];
}

export const PrecautionsCard: React.FC<PrecautionsCardProps> = ({ precautions }) => {
  if (!precautions || precautions.length === 0) {
    return null;
  }

  const getLevelStyle = (level: string) => {
    switch (level) {
      case 'CRITICAL':
        return {
          icon: ShieldAlert,
          bg: 'bg-rose-500/10',
          border: 'border-rose-500/30',
          text: 'text-rose-400',
        };
      case 'WARNING':
        return {
          icon: AlertTriangle,
          bg: 'bg-amber-500/10',
          border: 'border-amber-500/30',
          text: 'text-amber-400',
        };
      default:
        return {
          icon: Info,
          bg: 'bg-blue-500/10',
          border: 'border-blue-500/20',
          text: 'text-blue-400',
        };
    }
  };

  return (
    <div className="bg-navy-900 border border-navy-800 rounded-2xl p-6 sm:p-8 shadow-xl space-y-4">
      <div className="border-b border-navy-800 pb-4 text-left">
        <h3 className="text-lg font-bold text-white flex items-center gap-2">
          <CheckCircle2 className="w-5 h-5 text-emerald-400" />
          <span>Recommended Purchasing Precautions</span>
        </h3>
        <p className="text-xs text-slate-400 mt-0.5">
          Actionable buyer safeguards tailored to the signals discovered on this product page
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
        {precautions.map((p, idx) => {
          const style = getLevelStyle(p.level);
          const IconComp = style.icon;

          return (
            <div
              key={idx}
              className={`p-4 rounded-xl border ${style.border} ${style.bg} flex items-start gap-3.5 text-left`}
            >
              <div className="shrink-0 mt-0.5">
                <IconComp className={`w-5 h-5 ${style.text}`} />
              </div>
              <div className="space-y-1">
                <h4 className="text-sm font-semibold text-white">{p.title}</h4>
                <p className="text-xs text-slate-300 leading-relaxed">{p.description}</p>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
