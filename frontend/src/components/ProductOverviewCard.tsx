import React from 'react';
import { Globe, Lock, Unlock, Tag, Store, Star, Box, ExternalLink, Calendar } from 'lucide-react';
import type { AnalyzeResponse } from '../types';

interface ProductOverviewCardProps {
  data: AnalyzeResponse;
}

export const ProductOverviewCard: React.FC<ProductOverviewCardProps> = ({ data }) => {
  const { extracted_data, submitted_url, final_url, analysis_timestamp } = data;
  const title = extracted_data.title.value || "Product title not extracted";
  const priceVal = extracted_data.price.value;
  const currencyVal = extracted_data.currency.value || "";
  const sellerVal = extracted_data.seller.value;
  const ratingVal = extracted_data.rating.value;
  const reviewCountVal = extracted_data.review_count.value;
  const availVal = extracted_data.availability.value;
  const domainVal = extracted_data.domain.value || "Unknown domain";

  const formattedDate = new Date(analysis_timestamp).toLocaleString();

  return (
    <div className="bg-navy-900 border border-navy-800 rounded-2xl p-6 sm:p-8 shadow-xl">
      {/* Header bar: Domain, HTTPS, Timestamp */}
      <div className="flex flex-wrap items-center justify-between gap-3 pb-6 border-b border-navy-800">
        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg text-xs font-mono font-medium bg-navy-800 text-slate-200 border border-navy-700">
            <Globe className="w-3.5 h-3.5 text-brand-accent" />
            <span>{domainVal}</span>
          </div>

          <div
            className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-lg text-xs font-medium border ${
              extracted_data.is_https
                ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20'
                : 'bg-rose-500/10 text-rose-400 border-rose-500/20'
            }`}
          >
            {extracted_data.is_https ? (
              <>
                <Lock className="w-3.5 h-3.5" />
                <span>HTTPS Secured</span>
              </>
            ) : (
              <>
                <Unlock className="w-3.5 h-3.5" />
                <span>Insecure (HTTP)</span>
              </>
            )}
          </div>

          {extracted_data.has_structured_data && (
            <span className="inline-flex items-center px-2.5 py-1 rounded-lg text-xs font-medium bg-brand-500/10 text-brand-accent border border-brand-500/20">
              Schema.org JSON-LD
            </span>
          )}
        </div>

        <div className="flex items-center gap-1.5 text-xs text-slate-500 font-mono">
          <Calendar className="w-3.5 h-3.5" />
          <span>{formattedDate}</span>
        </div>
      </div>

      {/* Main product title */}
      <div className="py-6 space-y-2">
        <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
          Target Product
        </span>
        <h2 className="text-xl sm:text-2xl font-bold text-white tracking-tight leading-snug">
          {title}
        </h2>
        <div className="flex items-center gap-2 pt-1">
          <span className="text-xs text-slate-500">Submitted Target:</span>
          <a
            href={submitted_url}
            target="_blank"
            rel="noopener noreferrer"
            className="text-xs font-mono text-brand-accent hover:underline inline-flex items-center gap-1 truncate max-w-lg"
          >
            <span>{submitted_url}</span>
            <ExternalLink className="w-3 h-3 shrink-0" />
          </a>
        </div>
        {final_url && final_url !== submitted_url && (
          <div className="text-xs font-mono text-slate-400 pl-4 border-l-2 border-navy-700">
            Resolved Redirect: <span className="text-slate-300">{final_url}</span>
          </div>
        )}
      </div>

      {/* Primary Key Product Attributes Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 pt-4 border-t border-navy-800">
        {/* Price */}
        <div className="p-4 rounded-xl bg-navy-950/60 border border-navy-800/80">
          <div className="flex items-center gap-1.5 text-xs text-slate-400 mb-1">
            <Tag className="w-3.5 h-3.5 text-slate-400" />
            <span>Listed Price</span>
          </div>
          <div className="text-base sm:text-lg font-bold text-white">
            {priceVal ? (
              <span className="font-mono">
                {priceVal} <span className="text-xs text-slate-400">{currencyVal}</span>
              </span>
            ) : (
              <span className="text-xs text-slate-500 italic">Unavailable</span>
            )}
          </div>
          <div className="text-[10px] text-slate-500 mt-1 truncate">
            {extracted_data.price.source_method}
          </div>
        </div>

        {/* Seller */}
        <div className="p-4 rounded-xl bg-navy-950/60 border border-navy-800/80">
          <div className="flex items-center gap-1.5 text-xs text-slate-400 mb-1">
            <Store className="w-3.5 h-3.5 text-slate-400" />
            <span>Merchant / Brand</span>
          </div>
          <div className="text-sm sm:text-base font-semibold text-white truncate">
            {sellerVal ? (
              <span>{sellerVal}</span>
            ) : (
              <span className="text-xs text-slate-500 italic">Not Declared</span>
            )}
          </div>
          <div className="text-[10px] text-slate-500 mt-1 truncate">
            {extracted_data.seller.source_method}
          </div>
        </div>

        {/* Rating & Reviews */}
        <div className="p-4 rounded-xl bg-navy-950/60 border border-navy-800/80">
          <div className="flex items-center gap-1.5 text-xs text-slate-400 mb-1">
            <Star className="w-3.5 h-3.5 text-amber-400" />
            <span>Rating &amp; Reviews</span>
          </div>
          <div className="text-sm sm:text-base font-semibold text-white">
            {ratingVal ? (
              <span className="font-mono">
                {ratingVal} <span className="text-xs text-slate-400">★</span>
              </span>
            ) : (
              <span className="text-xs text-slate-500 italic">No Rating</span>
            )}
            {reviewCountVal && (
              <span className="text-xs text-slate-400 block font-normal">
                ({reviewCountVal} reviews)
              </span>
            )}
          </div>
          <div className="text-[10px] text-slate-500 mt-1 truncate">
            {extracted_data.rating.source_method}
          </div>
        </div>

        {/* Availability */}
        <div className="p-4 rounded-xl bg-navy-950/60 border border-navy-800/80">
          <div className="flex items-center gap-1.5 text-xs text-slate-400 mb-1">
            <Box className="w-3.5 h-3.5 text-slate-400" />
            <span>Availability</span>
          </div>
          <div className="text-sm sm:text-base font-semibold text-white truncate">
            {availVal ? (
              <span className="text-emerald-400">{availVal}</span>
            ) : (
              <span className="text-xs text-slate-500 italic">Could not verify</span>
            )}
          </div>
          <div className="text-[10px] text-slate-500 mt-1 truncate">
            {extracted_data.availability.source_method}
          </div>
        </div>
      </div>
    </div>
  );
};
