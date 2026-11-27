
import React from 'react';
import { Star, MessageSquare, Info, BarChart2 } from 'lucide-react';
import type { CustomerSatisfactionAssessment } from '../types';

interface CustomerSatisfactionCardProps {
  satisfaction?: CustomerSatisfactionAssessment | null;
}

export const CustomerSatisfactionCard: React.FC<CustomerSatisfactionCardProps> = ({
  satisfaction,
}) => {
  if (!satisfaction) return null;

  const {
    overall_published_rating,
    reported_total_review_count,
    reviews_analyzed_count,
    review_source,
    status,
    summary,
    review_reliability_explanation,
    review_analysis_limitations,
    disclaimer,
  } = satisfaction;

  const hasReviews = Boolean(
    overall_published_rating || reported_total_review_count
  );

  return (
    <div className="bg-navy-900 border border-navy-800 rounded-2xl p-6 sm:p-8 shadow-xl text-left space-y-6">

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-navy-800 pb-4">
        <div>
          <h3 className="text-lg font-bold text-white flex items-center gap-2">
            <Star className="w-5 h-5 text-amber-400" />
            <span>Customer Satisfaction &amp; Review Reliability</span>
          </h3>

          <p className="text-xs text-slate-400 mt-0.5">
            Published ratings and available review metadata.
            Review authenticity is not independently verified.
          </p>
        </div>

        {hasReviews && (
          <div className="flex items-center gap-3 flex-wrap">
            {overall_published_rating && (
              <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-amber-500/10 border border-amber-500/20 text-amber-400 font-bold font-mono text-base">
                <Star className="w-4 h-4 fill-current" />
                <span>{overall_published_rating}</span>
                <span className="text-xs text-slate-400 font-normal">
                  / 5.0
                </span>
              </div>
            )}

            {reported_total_review_count && (
              <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-navy-950 border border-navy-800 text-slate-300 font-mono text-xs">
                <MessageSquare className="w-3.5 h-3.5 text-slate-400" />
                <span>{reported_total_review_count} reported reviews</span>
              </div>
            )}
          </div>
        )}
      </div>

      <div className="p-4 rounded-xl bg-navy-950/70 border border-navy-800 space-y-3">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <h4 className="text-sm font-semibold text-white">
            {summary}
          </h4>

          <span className="text-[10px] font-mono px-2 py-1 rounded bg-navy-900 border border-navy-700 text-slate-400">
            {status}
          </span>
        </div>

        <div className="flex items-start gap-2 text-xs text-slate-300">
          <BarChart2 className="w-4 h-4 text-brand-accent shrink-0 mt-0.5" />
          <span>
            <strong className="text-slate-200">
              Review Reliability:{' '}
            </strong>
            {review_reliability_explanation}
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2 border-t border-navy-800">
          <div>
            <p className="text-[10px] uppercase tracking-wider text-slate-500">
              Review data source
            </p>
            <p className="text-xs text-slate-300 mt-1">
              {review_source || 'Not available'}
            </p>
          </div>

          <div>
            <p className="text-[10px] uppercase tracking-wider text-slate-500">
              Detailed snippets extracted
            </p>
            <p className="text-xs text-slate-300 mt-1">
              {reviews_analyzed_count}
            </p>
          </div>
        </div>
      </div>

      {review_analysis_limitations && (
        <div className="flex items-start gap-2.5 text-xs text-slate-400 bg-navy-950/40 p-3.5 rounded-xl border border-navy-800/60">
          <Info className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
          <p className="leading-relaxed">
            {review_analysis_limitations}
          </p>
        </div>
      )}

      <div className="flex items-start gap-2.5 text-xs text-slate-500 bg-navy-950/40 p-3.5 rounded-xl border border-navy-800/60">
        <Info className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
        <p className="leading-relaxed">{disclaimer}</p>
      </div>
    </div>
  );
};
