from datetime import datetime, timezone
from fastapi import APIRouter
from backend.app.config import settings
from backend.app.models.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    HealthResponse,
    ExtractedProductData,
    RiskCategory,
)
from backend.app.security.url_validator import (
    validate_and_resolve_url,
    SecurityValidationError,
)
from backend.app.services.fetcher import safe_fetch_page
from backend.app.services.extractor import extract_product_data
from backend.app.services.risk_engine import assess_risk

router = APIRouter(prefix="/api")

DISCLAIMER_TEXT = (
    "ShopShield AI provides an automated, rule-based heuristic assessment for academic evaluation and educational awareness. "
    "It does not constitute financial, legal, or commercial advice. A low risk score does not guarantee absolute safety, "
    "and missing metadata does not prove malicious intent. Online shoppers should always verify merchants independently."
)

@router.get("/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse(
        status="healthy",
        project=settings.PROJECT_NAME,
        version=settings.VERSION,
        timestamp=datetime.now(timezone.utc).isoformat()
    )

@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_url(payload: AnalyzeRequest):
    raw_url = payload.url.strip() if payload.url else ""
    now_iso = datetime.now(timezone.utc).isoformat()

    # Step 1: Pre-validation & SSRF check
    try:
        validated_url, _ = validate_and_resolve_url(raw_url)
    except SecurityValidationError as e:
        return AnalyzeResponse(
            submitted_url=raw_url,
            final_url=None,
            analysis_timestamp=now_iso,
            analysis_status="ERROR",
            error_code=e.code,
            error_message=e.message,
            extracted_data=ExtractedProductData(),
            has_sufficient_evidence=False,
            risk_score=None,
            risk_category=RiskCategory.INSUFFICIENT_EVIDENCE,
            risk_summary="Analysis aborted due to security validation failure.",
            signals=[],
            precautions=[],
            methodology_notes=["Security validation stopped the request before any network connection was established."],
            limitations_disclaimer=DISCLAIMER_TEXT
        )

    # Step 2: Safe Page Fetching
    fetch_result = await safe_fetch_page(validated_url)

    if fetch_result.error_message:
        return AnalyzeResponse(
            submitted_url=raw_url,
            final_url=fetch_result.final_url,
            analysis_timestamp=now_iso,
            analysis_status="ERROR",
            http_status_code=fetch_result.status_code if fetch_result.status_code > 0 else None,
            error_code="FETCH_FAILED",
            error_message=fetch_result.error_message,
            extracted_data=ExtractedProductData(),
            has_sufficient_evidence=False,
            risk_score=None,
            risk_category=RiskCategory.INSUFFICIENT_EVIDENCE,
            risk_summary="Failed to retrieve product page.",
            signals=[],
            precautions=[],
            methodology_notes=["Network fetch was unsuccessful; no product data could be acquired."],
            limitations_disclaimer=DISCLAIMER_TEXT
        )

    # Step 3: Handle bot challenge, CAPTCHA, or blocked page honestly
    if fetch_result.is_blocked_or_challenge:
        return AnalyzeResponse(
            submitted_url=raw_url,
            final_url=fetch_result.final_url,
            analysis_timestamp=now_iso,
            analysis_status="BLOCKED",
            http_status_code=fetch_result.status_code,
            error_code="ACCESS_RESTRICTED",
            error_message=(
                "The target website denied automated access or presented an anti-bot challenge (e.g., CAPTCHA, Cloudflare, or HTTP 403/429). "
                "ShopShield AI strictly respects access controls and does not attempt to bypass security protections."
            ),
            extracted_data=ExtractedProductData(),
            has_sufficient_evidence=False,
            risk_score=None,
            risk_category=RiskCategory.INSUFFICIENT_EVIDENCE,
            risk_summary="Website is protected by anti-bot verification or restricted access. Analysis cannot proceed without page content.",
            signals=[],
            precautions=[],
            methodology_notes=["Target server rejected or challenged automated public inspection."],
            limitations_disclaimer=DISCLAIMER_TEXT
        )

    # Step 4: Extract product data with provenance
    extracted_data = extract_product_data(fetch_result.html_content, fetch_result.final_url)

    # Step 5: Evaluate risk signals and decision engine assessments
    (
        has_sufficient,
        risk_score,
        risk_category,
        risk_summary,
        signals,
        precautions,
        methodology_notes,
        purchase_recommendation,
        trust_assessment,
        customer_satisfaction,
        value_assessment,
        quality_assessment,
        seller_assessment,
    ) = assess_risk(extracted_data, fetch_result.final_url)

    analysis_status = "SUCCESS" if has_sufficient else "INSUFFICIENT_EVIDENCE"

    return AnalyzeResponse(
        submitted_url=raw_url,
        final_url=fetch_result.final_url,
        analysis_timestamp=now_iso,
        analysis_status=analysis_status,
        http_status_code=fetch_result.status_code,
        error_code=None,
        error_message=None,
        extracted_data=extracted_data,
        has_sufficient_evidence=has_sufficient,
        risk_score=risk_score,
        risk_category=risk_category,
        risk_summary=risk_summary,
        signals=signals,
        precautions=precautions,
        purchase_recommendation=purchase_recommendation,
        trust_assessment=trust_assessment,
        customer_satisfaction=customer_satisfaction,
        value_assessment=value_assessment,
        quality_assessment=quality_assessment,
        seller_assessment=seller_assessment,
        methodology_notes=methodology_notes,
        limitations_disclaimer=DISCLAIMER_TEXT
    )
