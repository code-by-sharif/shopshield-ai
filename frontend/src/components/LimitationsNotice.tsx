import React from 'react';
import { AlertCircle, BookOpen } from 'lucide-react';

interface LimitationsNoticeProps {
  methodologyNotes: string[];
  disclaimer: string;
}

export const LimitationsNotice: React.FC<LimitationsNoticeProps> = ({
  methodologyNotes,
  disclaimer,
}) => {
  return (
    <div className="bg-navy-900/60 border border-navy-800 rounded-2xl p-6 text-left space-y-4">
      <div className="flex items-center gap-2 text-slate-300 font-semibold text-sm">
        <BookOpen className="w-4 h-4 text-brand-accent" />
        <span>Academic Methodology &amp; Engineering Limitations</span>
      </div>

      <div className="text-xs text-slate-400 space-y-2">
        <ul className="list-disc list-inside space-y-1 text-slate-400">
          {methodologyNotes.map((note, idx) => (
            <li key={idx}>{note}</li>
          ))}
        </ul>
      </div>

      <div className="pt-3 border-t border-navy-800/80 flex items-start gap-2.5 text-xs text-slate-500">
        <AlertCircle className="w-4 h-4 shrink-0 mt-0.5 text-slate-400" />
        <p className="leading-relaxed">
          {disclaimer}
        </p>
      </div>
    </div>
  );
};
