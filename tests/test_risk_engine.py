from backend.app.services.extractor import extract_product_data
from backend.app.services.risk_engine import (
    assess_risk,
    evaluate_evidence_sufficiency,
)
from backend.app.models.schemas import (
    RiskCategory,
    PurchaseRecommendation,
    ExtractionStatus,
)
from tests.test_extractor import SAMPLE_JSON_LD_HTML, SAMPLE_EMPTY_HTML


def test_risk_engine_sufficient_evidence_does_not_auto_buy():
    data = extract_product_data(
        SAMPLE_JSON_LD_HTML,
        "https://example.com/headphones",
    )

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
        evidence_explorer,
    ) = assess_risk(data, "https://example.com/headphones")

    assert has_sufficient is True
    assert score is not None
    assert 0 <= score <= 30
    assert category == RiskCategory.LOW_RISK

    # Listing information alone must never produce an automatic BUY.
    assert (
        recommendation.verdict
        == PurchaseRecommendation.BUY_WITH_CAUTION
    )

    # Merchant trust has not been independently verified.
    assert trust_assessment.trust_score is None
    assert (
        trust_assessment.status
        == "NOT_INDEPENDENTLY_VERIFIED"
    )
    assert len(trust_assessment.supporting_evidence) > 0

    # Evidence Explorer
    assert isinstance(evidence_explorer, list)

    # Customer satisfaction
    assert customer_satisfaction.overall_published_rating == "4.6"
    assert customer_satisfaction.reported_total_review_count == "128"
    assert (
        customer_satisfaction.review_reliability_status
        == "SUFFICIENT_SAMPLE"
    )

    # Value for money
    assert value_assessment.status == "INSUFFICIENT_COMPARISON_DATA"
    assert value_assessment.reference_data_available is False

    # Product quality
    assert quality_assessment.status == "EXTRACTED_SPECIFICATIONS"
    assert len(quality_assessment.specifications) == 2
    assert "laboratory testing" in quality_assessment.distinction_note


def test_risk_engine_buy_with_caution():
    # Remove review data to simulate an unvetted listing.
    data = extract_product_data(
        SAMPLE_JSON_LD_HTML,
        "https://example.com/headphones",
    )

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
        evidence_explorer,
    ) = assess_risk(data, "https://example.com/headphones")

    assert has_sufficient is True
    assert (
        recommendation.verdict
        == PurchaseRecommendation.BUY_WITH_CAUTION
    )
    assert len(recommendation.unresolved_concerns) > 0

    assert any(
        "review" in concern.lower()
        for concern in recommendation.unresolved_concerns
    )

    assert isinstance(evidence_explorer, list)


def test_missing_metadata_does_not_cause_avoid():
    # Missing seller and reviews must not automatically mean AVOID.
    data = extract_product_data(
        SAMPLE_JSON_LD_HTML,
        "https://example.com/headphones",
    )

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
        evidence_explorer,
    ) = assess_risk(data, "https://example.com/headphones")

    # Missing metadata alone must NEVER trigger AVOID.
    assert recommendation.verdict != PurchaseRecommendation.AVOID

    assert recommendation.verdict in (
        PurchaseRecommendation.BUY_WITH_CAUTION,
        PurchaseRecommendation.INSUFFICIENT_INFORMATION,
    )

    assert isinstance(evidence_explorer, list)


def test_risk_engine_avoid_insecure_transport():
    # Insecure HTTP must be treated as a material risk.
    data = extract_product_data(
        SAMPLE_JSON_LD_HTML,
        "http://unencrypted-store.com/item",
    )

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
        evidence_explorer,
    ) = assess_risk(
        data,
        "http://unencrypted-store.com/item",
    )

    assert recommendation.verdict == PurchaseRecommendation.AVOID
    assert "AVOID" in recommendation.headline

    http_signal = next(
        (
            signal
            for signal in signals
            if signal.signal_id == "SEC-01"
        ),
        None,
    )

    assert http_signal is not None
    assert http_signal.outcome.value == "DANGER"
    assert isinstance(evidence_explorer, list)


def test_risk_engine_insufficient_evidence():
    data = extract_product_data(
        SAMPLE_EMPTY_HTML,
        "https://myblog.com/post",
    )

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
        evidence_explorer,
    ) = assess_risk(data, "https://myblog.com/post")

    assert has_sufficient is False
    assert score is None
    assert category == RiskCategory.INSUFFICIENT_EVIDENCE

    assert (
        recommendation.verdict
        == PurchaseRecommendation.INSUFFICIENT_INFORMATION
    )

    assert trust_assessment.trust_score is None
    assert isinstance(evidence_explorer, list)