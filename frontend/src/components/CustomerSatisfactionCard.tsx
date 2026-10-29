import React from 'react';
import { Star, MessageSquare, Info, BarChart2 } from 'lucide-react';
import type { CustomerSatisfactionAssessment } from '../types';

interface CustomerSatisfactionCardProps {
  satisfaction?: CustomerSatisfactionAssessment;
}

export const CustomerSatisfactionCard: React.FC<CustomerSatisfactionCardProps> = ({
  satisfaction,
}) => {
  if (!satisfaction) return null;

  const {
    rating_value,
    review_count,
    summary,
    review_reliability_status,
    review_reliability_explanation,
    disclaimer,
  } = satisfaction;

  const hasReviews = Boolean(rating_value || review_count);

  return (
    <div className="bg-navy-900 border border-navy-800 rounded-2xl p-6 sm:p-8 shadow-xl text-left space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-navy-800 pb-4">
        <div>
          <h3 className="text-lg font-bold text-white flex items-center gap-2">
            <Star className="w-5 h-5 text-amber-400" />
            <span>Customer Satisfaction &amp; Review Reliability</span>
          </h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Public storefront feedback audit with statistical sample size verification
          </p>
        </div>

        {hasReviews && (
          <div className="flex items-center gap-3">
            {rating_value && (
              <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-amber-500/10 border border-amber-500/20 text-amber-400 font-bold font-mono text-base">
                <span>★</span>
                <span>{rating_value}</span>
                <span className="text-xs text-slate-400 font-normal">/ 5.0</span>
              </div>
            )}
            {review_count && (
              <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-navy-950 border border-navy-800 text-slate-300 font-mono text-xs">
                <MessageSquare className="w-3.5 h-3.5 text-slate-400" />
                <span>{review_count} reviews</span>
              </div>
            )}
          </div>
        )}
      </div>

      <div className="p-4 rounded-xl bg-navy-950/70 border border-navy-800 space-y-2">
        <div className="flex items-center justify-between">
          <h4 className="text-sm font-semibold text-white">{summary}</h4>
          <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-navy-900 border border-navy-700 text-slate-400">
            {review_reliability_status}
          </span>
        </div>
        <div className="flex items-start gap-2 text-xs text-slate-300">
          <BarChart2 className="w-4 h-4 text-brand-accent shrink-0 mt-0.5" />
          <span>
            <strong className="text-slate-200">Statistical Reliability: </strong>
            {review_reliability_explanation}
          </span>
        </div>
      </div>

      <div className="flex items-start gap-2.5 text-xs text-slate-500 bg-navy-950/40 p-3.5 rounded-xl border border-navy-800/60">
        <Info className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
        <p className="leading-relaxed">{disclaimer}</p>
      </div>
    </div>
  );
};
