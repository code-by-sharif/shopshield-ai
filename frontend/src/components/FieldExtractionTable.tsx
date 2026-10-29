import React from 'react';
import { Database, CheckCircle, XCircle, AlertCircle } from 'lucide-react';
import type { ExtractedProductData, FieldProvenance } from '../types';

interface FieldExtractionTableProps {
  extractedData: ExtractedProductData;
}

export const FieldExtractionTable: React.FC<FieldExtractionTableProps> = ({ extractedData }) => {
  const fields: { label: string; key: string; item: FieldProvenance }[] = [
    { label: 'Product Title', key: 'title', item: extractedData.title },
    { label: 'Brand / Manufacturer', key: 'brand', item: extractedData.brand },
    { label: 'Product Image', key: 'image_url', item: extractedData.image_url },
    { label: 'Listed Price', key: 'price', item: extractedData.price },
    { label: 'Price Currency', key: 'currency', item: extractedData.currency },
    { label: 'Seller / Merchant', key: 'seller', item: extractedData.seller },
    { label: 'Customer Rating', key: 'rating', item: extractedData.rating },
    { label: 'Review Count', key: 'review_count', item: extractedData.review_count },
    { label: 'Stock Availability', key: 'availability', item: extractedData.availability },
    { label: 'Warranty Terms', key: 'warranty', item: extractedData.warranty },
    { label: 'Return Policy', key: 'return_policy', item: extractedData.return_policy },
    { label: 'Domain Host', key: 'domain', item: extractedData.domain },
    { label: 'Canonical Link', key: 'canonical_url', item: extractedData.canonical_url },
    { label: 'Meta Description', key: 'page_description', item: extractedData.page_description },
  ];

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'AVAILABLE':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
            <CheckCircle className="w-3 h-3" />
            <span>Extracted</span>
          </span>
        );
      case 'COULD_NOT_VERIFY':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-medium bg-amber-500/10 text-amber-400 border border-amber-500/20">
            <AlertCircle className="w-3 h-3" />
            <span>Unverified</span>
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-medium bg-slate-800 text-slate-400 border border-navy-700">
            <XCircle className="w-3 h-3" />
            <span>Unavailable</span>
          </span>
        );
    }
  };

  return (
    <div className="bg-navy-900 border border-navy-800 rounded-2xl p-6 sm:p-8 shadow-xl space-y-4 text-left">
      <div className="flex items-center justify-between border-b border-navy-800 pb-4">
        <div>
          <h3 className="text-lg font-bold text-white flex items-center gap-2">
            <Database className="w-5 h-5 text-brand-accent" />
            <span>Field-Level Extraction Provenance</span>
          </h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Transparent tracking of which attributes were extracted, extraction strategy, and raw status
          </p>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse text-xs sm:text-sm">
          <thead>
            <tr className="border-b border-navy-800 text-slate-400 font-semibold text-xs uppercase tracking-wider">
              <th className="py-3 px-3">Field</th>
              <th className="py-3 px-3">Status</th>
              <th className="py-3 px-3">Extracted Value</th>
              <th className="py-3 px-3">Strategy / Provenance</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-navy-800/60 font-mono">
            {fields.map(({ label, key, item }) => (
              <tr key={key} className="hover:bg-navy-850/50 transition">
                <td className="py-3 px-3 font-sans font-medium text-slate-200 whitespace-nowrap">
                  {label}
                </td>
                <td className="py-3 px-3 whitespace-nowrap">
                  {getStatusBadge(item.status)}
                </td>
                <td className="py-3 px-3 text-slate-100 max-w-xs truncate font-sans">
                  {item.value ? String(item.value) : <span className="text-slate-500 italic">None</span>}
                </td>
                <td className="py-3 px-3 text-slate-400 max-w-sm truncate text-xs font-sans">
                  <span className="text-brand-accent/90">{item.source_method}</span>
                  {item.notes && <span className="text-slate-500 block text-[11px]">{item.notes}</span>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
