import React, { useEffect, useState } from 'react';
import { Shield, Loader2, XCircle } from 'lucide-react';

interface AnalysisLoadingProps {
  url: string;
  onCancel: () => void;
}

const STEPS = [
  "Resolving DNS & verifying network routing...",
  "Applying SSRF & cloud metadata protections...",
  "Connecting to public web server & fetching HTML...",
  "Parsing Schema.org JSON-LD & catalog metadata...",
  "Evaluating deterministic risk engine signals..."
];

export const AnalysisLoading: React.FC<AnalysisLoadingProps> = ({ url, onCancel }) => {
  const [currentStep, setCurrentStep] = useState(0);

  useEffect(() => {
    const interval = setInterval(() => {
      setCurrentStep((prev) => (prev < STEPS.length - 1 ? prev + 1 : prev));
    }, 1200);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="py-16 px-4 max-w-xl mx-auto text-center">
      <div className="bg-navy-900 border border-navy-800 rounded-2xl p-8 shadow-2xl relative overflow-hidden">
        <div className="w-16 h-16 rounded-2xl bg-brand-500/10 border border-brand-500/20 flex items-center justify-center mx-auto mb-6 relative">
          <Shield className="w-8 h-8 text-brand-accent animate-pulse" />
          <Loader2 className="w-12 h-12 text-brand-500/40 animate-spin absolute" />
        </div>

        <h3 className="text-xl font-bold text-white mb-2">Analyzing Product Risk</h3>
        
        <p className="text-xs font-mono text-slate-400 truncate max-w-md mx-auto mb-6 px-3 py-1.5 bg-navy-950 rounded-lg border border-navy-800">
          {url}
        </p>

        {/* Step indicator */}
        <div className="space-y-3 text-left max-w-md mx-auto mb-8">
          {STEPS.map((stepText, idx) => {
            const isCompleted = idx < currentStep;
            const isCurrent = idx === currentStep;

            return (
              <div
                key={idx}
                className={`flex items-center gap-3 text-xs sm:text-sm transition-all duration-300 ${
                  isCurrent
                    ? 'text-brand-accent font-semibold'
                    : isCompleted
                    ? 'text-slate-400'
                    : 'text-slate-600'
                }`}
              >
                <div
                  className={`w-5 h-5 rounded-full flex items-center justify-center text-[10px] shrink-0 border ${
                    isCurrent
                      ? 'border-brand-accent text-brand-accent animate-spin'
                      : isCompleted
                      ? 'border-emerald-500 bg-emerald-500/20 text-emerald-400'
                      : 'border-navy-700 bg-navy-800 text-slate-600'
                  }`}
                >
                  {isCompleted ? '✓' : idx + 1}
                </div>
                <span className="truncate">{stepText}</span>
              </div>
            );
          })}
        </div>

        <button
          onClick={onCancel}
          className="inline-flex items-center gap-2 px-4 py-2 text-xs font-medium text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 border border-navy-700 hover:border-rose-500/30 rounded-xl transition"
        >
          <XCircle className="w-4 h-4" />
          <span>Cancel Analysis</span>
        </button>
      </div>
    </div>
  );
};
