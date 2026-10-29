import pytest
from backend.app.services.extractor import extract_product_data
from backend.app.services.risk_engine import assess_risk, evaluate_evidence_sufficiency
from backend.app.models.schemas import RiskCategory, PurchaseRecommendation, ExtractionStatus
from tests.test_extractor import SAMPLE_JSON_LD_HTML, SAMPLE_EMPTY_HTML

def test_risk_engine_sufficient_evidence_buy():
    data = extract_product_data(SAMPLE_JSON_LD_HTML, "https://example.com/headphones")
    
    is_sufficient, reason = evaluate_evidence_sufficiency(data)
    assert is_sufficient is True

    (
        has_sufficient,
        score,
        category,
        summary,
        signals,
        precautions,
        notes,
        recommendation,
        trust_assessment,
        customer_satisfaction,
        value_assessment,
        quality_assessment,
        seller_assessment,
    ) = assess_risk(data, "https://example.com/headphones")

    assert has_sufficient is True
    assert score is not None
    assert 0 <= score <= 30
    assert category == RiskCategory.LOW_RISK
    assert recommendation.verdict == PurchaseRecommendation.BUY
    assert "BUY" in recommendation.headline

    # Trust Score is 100 - score
    assert trust_assessment.trust_score == 100 - score
    assert trust_assessment.status == "HIGH_TRUST"
    assert len(trust_assessment.supporting_evidence) > 0

    # Customer satisfaction
    assert customer_satisfaction.rating_value == "4.6"
    assert customer_satisfaction.review_count == "128"
    assert customer_satisfaction.review_reliability_status == "SUFFICIENT_SAMPLE"

    # Value for money
    assert value_assessment.status == "INSUFFICIENT_COMPARISON_DATA"
    assert value_assessment.reference_data_available is False

    # Product quality
    assert quality_assessment.status == "EXTRACTED_SPECIFICATIONS"
    assert len(quality_assessment.specifications) == 2
    assert "laboratory testing" in quality_assessment.distinction_note

def test_risk_engine_buy_with_caution():
    # Remove review count to simulate unvetted new listing
    data = extract_product_data(SAMPLE_JSON_LD_HTML, "https://example.com/headphones")
    data.review_count.status = ExtractionStatus.UNAVAILABLE
    data.review_count.value = None
    data.rating.status = ExtractionStatus.UNAVAILABLE
    data.rating.value = None

    (
        has_sufficient,
        score,
        category,
        summary,
        signals,
        precautions,
        notes,
        recommendation,
        trust_assessment,
        customer_satisfaction,
        value_assessment,
        quality_assessment,
        seller_assessment,
    ) = assess_risk(data, "https://example.com/headphones")

    assert has_sufficient is True
    assert recommendation.verdict == PurchaseRecommendation.BUY_WITH_CAUTION
    assert len(recommendation.unresolved_concerns) > 0
    assert any("review" in c.lower() for c in recommendation.unresolved_concerns)

def test_missing_metadata_does_not_cause_avoid():
    # Product has missing seller and missing reviews, but valid title, price, and HTTPS
    data = extract_product_data(SAMPLE_JSON_LD_HTML, "https://example.com/headphones")
    data.seller.status = ExtractionStatus.UNAVAILABLE
    data.seller.value = None
    data.brand.status = ExtractionStatus.UNAVAILABLE
    data.brand.value = None
    data.review_count.status = ExtractionStatus.UNAVAILABLE
    data.review_count.value = None

    (
        has_sufficient,
        score,
        category,
        summary,
        signals,
        precautions,
        notes,
        recommendation,
        trust_assessment,
        customer_satisfaction,
        value_assessment,
        quality_assessment,
        seller_assessment,
    ) = assess_risk(data, "https://example.com/headphones")

    # Missing metadata alone must NEVER trigger AVOID
    assert recommendation.verdict != PurchaseRecommendation.AVOID
    assert recommendation.verdict in (PurchaseRecommendation.BUY_WITH_CAUTION, PurchaseRecommendation.INSUFFICIENT_INFORMATION)

def test_risk_engine_avoid_insecure_transport():
    # Insecure HTTP
    data = extract_product_data(SAMPLE_JSON_LD_HTML, "http://unencrypted-store.com/item")
    data.is_https = False

    (
        has_sufficient,
        score,
        category,
        summary,
        signals,
        precautions,
        notes,
        recommendation,
        trust_assessment,
        customer_satisfaction,
        value_assessment,
        quality_assessment,
        seller_assessment,
    ) = assess_risk(data, "http://unencrypted-store.com/item")

    # Material risk must trigger AVOID
    assert recommendation.verdict == PurchaseRecommendation.AVOID
    assert "AVOID" in recommendation.headline

    http_signal = next((s for s in signals if s.signal_id == "SEC-01"), None)
    assert http_signal is not None
    assert http_signal.outcome.value == "DANGER"

def test_risk_engine_insufficient_evidence():
    data = extract_product_data(SAMPLE_EMPTY_HTML, "https://myblog.com/post")

    (
        has_sufficient,
        score,
        category,
        summary,
        signals,
        precautions,
        notes,
        recommendation,
        trust_assessment,
        customer_satisfaction,
        value_assessment,
        quality_assessment,
        seller_assessment,
    ) = assess_risk(data, "https://myblog.com/post")

    assert has_sufficient is False
    assert score is None
    assert category == RiskCategory.INSUFFICIENT_EVIDENCE
    assert recommendation.verdict == PurchaseRecommendation.INSUFFICIENT_INFORMATION
    assert trust_assessment.trust_score is None
