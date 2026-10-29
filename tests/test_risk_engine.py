import pytest
from backend.app.services.extractor import extract_product_data
from backend.app.services.risk_engine import assess_risk, evaluate_evidence_sufficiency
from backend.app.models.schemas import RiskCategory
from tests.test_extractor import SAMPLE_JSON_LD_HTML, SAMPLE_EMPTY_HTML

def test_risk_engine_sufficient_evidence():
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
        notes
    ) = assess_risk(data, "https://example.com/headphones")

    assert has_sufficient is True
    assert score is not None
    assert 0 <= score <= 100
    assert category in (RiskCategory.LOW_RISK, RiskCategory.MEDIUM_RISK)
    assert len(signals) >= 4
    assert len(precautions) > 0

def test_risk_engine_insufficient_evidence():
    data = extract_product_data(SAMPLE_EMPTY_HTML, "https://myblog.com/post")

    (
        has_sufficient,
        score,
        category,
        summary,
        signals,
        precautions,
        notes
    ) = assess_risk(data, "https://myblog.com/post")

    assert has_sufficient is False
    assert score is None
    assert category == RiskCategory.INSUFFICIENT_EVIDENCE
    assert "Insufficient data" in summary

def test_http_insecure_transport_impact():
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
        notes
    ) = assess_risk(data, "http://unencrypted-store.com/item")

    # Look for the HTTP danger signal
    http_signal = next((s for s in signals if s.signal_id == "SEC-01"), None)
    assert http_signal is not None
    assert http_signal.outcome.value == "DANGER"
    assert http_signal.score_impact == 35
