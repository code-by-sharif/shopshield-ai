
import React from 'react';
import { ArrowLeft, RefreshCw } from 'lucide-react';
import type { AnalyzeResponse } from '../types';
import { PurchaseRecommendationCard } from './PurchaseRecommendationCard';
import { ProductOverviewCard } from './ProductOverviewCard';
import { TrustAssessmentCard } from './TrustAssessmentCard';
import { RiskScoreGauge } from './RiskScoreGauge';
import { CustomerSatisfactionCard } from './CustomerSatisfactionCard';
import { ValueForMoneyCard } from './ValueForMoneyCard';
import { ProductQualityCard } from './ProductQualityCard';
import { SellerAssessmentCard } from './SellerAssessmentCard';
import { RiskSignalsList } from './RiskSignalsList';
import { FieldExtractionTable } from './FieldExtractionTable';
import { PrecautionsCard } from './PrecautionsCard';
import { LimitationsNotice } from './LimitationsNotice';

interface ResultsDashboardProps {
  data: AnalyzeResponse;
  onReset: () => void;
}

export const ResultsDashboard: React.FC<ResultsDashboardProps> = ({
  data,
  onReset,
}) => {
  return (
    <div className="py-8 sm:py-12 px-4 sm:px-6 lg:px-8 max-w-6xl mx-auto space-y-8">

      {/* Top Action Bar */}
      <div className="flex items-center justify-between gap-4">
        <button
          onClick={onReset}
          className="inline-flex items-center gap-2 text-xs sm:text-sm font-medium text-slate-300 hover:text-white px-3.5 py-2 rounded-xl bg-navy-900 border border-navy-800 hover:border-navy-700 transition"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Analyze Another Product</span>
        </button>

        <div className="text-right">
          <span className="text-xs text-slate-500 font-mono hidden sm:inline">
            Status: {data.analysis_status}
          </span>
        </div>
      </div>

      {/* 1. Final Purchase Recommendation */}
      <PurchaseRecommendationCard
        recommendation={data.purchase_recommendation ?? undefined}
      />

      {/* 2. Product Overview */}
      <ProductOverviewCard data={data} />

      {/* 3. Trust Assessment */}
      <TrustAssessmentCard
        trust={data.trust_assessment ?? undefined}
      />

      {/* Risk Index */}
      <RiskScoreGauge
        hasSufficientEvidence={data.has_sufficient_evidence}
        score={data.risk_score}
        category={data.risk_category}
        summary={data.risk_summary}
      />

      {/* 4. Customer Satisfaction & Review Reliability */}
      <CustomerSatisfactionCard
        satisfaction={data.customer_satisfaction ?? undefined}
      />

      {/* 5. Value for Money */}
      <ValueForMoneyCard
        valueAssessment={data.value_assessment ?? undefined}
      />

      {/* 6. Product Quality */}
      <ProductQualityCard
        quality={data.quality_assessment ?? undefined}
      />

      {/* 7. Seller Assessment */}
      <SellerAssessmentCard
        sellerAssessment={data.seller_assessment ?? undefined}
      />

      {/* 8. Actionable Precautions */}
      <PrecautionsCard precautions={data.precautions} />

      {/* 9. Risk Signals Audit */}
      <RiskSignalsList signals={data.signals} />

      {/* 10. Field Extraction Provenance */}
      <FieldExtractionTable extractedData={data.extracted_data} />

      {/* 11. Methodology & Limitations */}
      <LimitationsNotice
        methodologyNotes={data.methodology_notes}
        disclaimer={data.limitations_disclaimer}
      />

      {/* Bottom Re-analyze Button */}
      <div className="text-center pt-4">
        <button
          onClick={onReset}
          className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-gradient-to-r from-brand-600 to-blue-700 hover:from-brand-500 hover:to-blue-600 text-white font-medium text-sm transition shadow-lg shadow-brand-500/20"
        >
          <RefreshCw className="w-4 h-4" />
          <span>Analyze Another Product</span>
        </button>
      </div>

    </div>
  );
};