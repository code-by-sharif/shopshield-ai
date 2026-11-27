from urllib.parse import urlparse
from datetime import datetime, timezone

from fastapi import APIRouter
from bs4 import BeautifulSoup

from backend.app.config import settings

from backend.app.models.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    HealthResponse,
    ExtractedProductData,
    RiskCategory,
    AccessRestrictedInfo,
    Precaution,
)

from backend.app.security.url_validator import (
    validate_and_resolve_url,
    SecurityValidationError,
)

from backend.app.services.fetcher import safe_fetch_page
from backend.app.services.extractor import extract_product_data
from backend.app.services.risk_engine import assess_risk
from backend.app.services.link_security import analyze_link_security
from backend.app.services.threat_intel import run_threat_intelligence
from backend.app.services.scam_detector import run_scam_detection


router = APIRouter(prefix="/api")


DISCLAIMER_TEXT = (
    "ShopShield AI provides an automated, rule-based heuristic assessment "
    "for academic evaluation and educational awareness. It does not "
    "constitute financial, legal, or commercial advice. A low risk score "
    "does not guarantee absolute safety, and missing metadata does not "
    "prove malicious intent. Online shoppers should always verify "
    "merchants independently."
)


@router.get("/health", response_model=HealthResponse)
async def health_check():

    return HealthResponse(
        status="healthy",
        project=settings.PROJECT_NAME,
        version=settings.VERSION,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_url(payload: AnalyzeRequest):

    raw_url = payload.url.strip() if payload.url else ""

    now_iso = datetime.now(timezone.utc).isoformat()

    # ========================================================
    # STEP 1: URL VALIDATION AND SSRF PROTECTION
    # ========================================================

    try:

        validated_url, resolved_ips = validate_and_resolve_url(raw_url)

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

            risk_summary=(
                "Analysis stopped because the submitted URL failed "
                "security validation."
            ),

            signals=[],
            precautions=[],

            methodology_notes=[
                "URL validation failed.",
                "No website request was performed.",
                "The URL was rejected by the SSRF protection layer.",
            ],

            limitations_disclaimer=DISCLAIMER_TEXT,
        )

    # ========================================================
    # STEP 2: OPTIONAL THREAT INTELLIGENCE
    # ========================================================

    threat_intel_results = []

    if settings.ENABLE_THREAT_INTEL:

        try:
            threat_intel_results = await run_threat_intelligence(
                validated_url
            )

        except Exception:
            # Threat intelligence failure must not block analysis.
            threat_intel_results = []

    # ========================================================
    # STEP 3: INDEPENDENT LINK SECURITY ANALYSIS
    # ========================================================

    try:

        link_security = analyze_link_security(
            submitted_url=raw_url,
            validated_url=validated_url,
            resolved_ips=resolved_ips,
            threat_intelligence=threat_intel_results,
        )

    except Exception:

        # An analysis failure must not accidentally mark
        # the URL as safe.

        link_security = None

    # ========================================================
    # STEP 4: SAFELY FETCH THE WEBSITE
    # ========================================================

    try:

        fetch_result = await safe_fetch_page(validated_url)

    except SecurityValidationError as e:

        return AnalyzeResponse(
            submitted_url=raw_url,
            final_url=validated_url,

            link_security=link_security,

            analysis_timestamp=now_iso,
            analysis_status="ERROR",

            error_code=e.code,
            error_message=e.message,

            extracted_data=ExtractedProductData(
                is_https=validated_url.lower().startswith("https://")
            ),

            has_sufficient_evidence=False,
            risk_score=None,
            risk_category=RiskCategory.INSUFFICIENT_EVIDENCE,

            risk_summary=(
                "The destination was rejected during redirect security "
                "validation. Product information could not be retrieved."
            ),

            signals=[],
            precautions=[],

            methodology_notes=[
                "The initial URL passed security validation.",
                "A redirect destination failed security validation.",
                "The unsafe redirect was not followed further.",
                "Independent link-security results are provided where available.",
            ],

            limitations_disclaimer=DISCLAIMER_TEXT,
        )

    # ========================================================
    # STEP 5: HANDLE NETWORK AND FETCH ERRORS
    # ========================================================

    if fetch_result.error_message:

        final_url = fetch_result.final_url or validated_url

        return AnalyzeResponse(
            submitted_url=raw_url,
            final_url=final_url,

            link_security=link_security,

            redirect_chain=fetch_result.redirect_chain,
            is_shortened_url=fetch_result.is_shortened_url,

            analysis_timestamp=now_iso,
            analysis_status="ERROR",

            http_status_code=(
                fetch_result.status_code
                if fetch_result.status_code > 0
                else None
            ),

            error_code="FETCH_FAILED",
            error_message=fetch_result.error_message,

            extracted_data=ExtractedProductData(
                domain={
                    "value": urlparse(final_url).hostname,
                    "status": "AVAILABLE",
                    "source_method": "URL parsing",
                    "source_url": final_url,
                    "retrieval_timestamp": now_iso,
                    "is_derived": True,
                    "uncertainty_note": (
                        "Domain identified from the resolved URL. "
                        "This does not verify merchant legitimacy."
                    ),
                },
                is_https=final_url.lower().startswith("https://"),
            ),

            has_sufficient_evidence=False,
            risk_score=None,
            risk_category=RiskCategory.INSUFFICIENT_EVIDENCE,

            risk_summary=(
                "The website could not be retrieved. "
                "Independent link-security results may still be available."
            ),

            signals=[],
            precautions=[],

            methodology_notes=[
                "The submitted URL passed initial security validation.",
                "The website fetch was unsuccessful.",
                "No product information was fabricated.",
                "Link security analysis was performed independently of product extraction.",
            ],

            limitations_disclaimer=DISCLAIMER_TEXT,
        )

    # ========================================================
    # STEP 6: HANDLE CAPTCHA AND ACCESS RESTRICTIONS
    # ========================================================

    if fetch_result.is_blocked_or_challenge:

        restriction = (
            fetch_result.restriction_type or "ACCESS_RESTRICTED"
        )

        restriction_messages = {

            "CAPTCHA_CHALLENGE": (
                "The website presented a CAPTCHA verification page. "
                "ShopShield AI cannot access product information "
                "without completing the website's verification."
            ),

            "CLOUDFLARE_CHALLENGE": (
                "The website presented a Cloudflare security challenge. "
                "Automated inspection cannot continue."
            ),

            "HTTP_403_FORBIDDEN": (
                "The website returned HTTP 403 Forbidden and denied "
                "automated access."
            ),

            "HTTP_429_RATE_LIMITED": (
                "The website returned HTTP 429 Too Many Requests. "
                "Automated requests are currently rate-limited."
            ),
        }

        message = restriction_messages.get(
            restriction,
            "The website restricted automated access. "
            "Product analysis cannot continue."
        )

        final_url = fetch_result.final_url or validated_url

        # Extract only information that can legitimately
        # be derived from the resolved URL.
        parsed_final_url = urlparse(final_url)

        final_domain = parsed_final_url.hostname

        return AnalyzeResponse(

            submitted_url=raw_url,
            final_url=final_url,

            # Independent security results are retained.
            link_security=link_security,

            redirect_chain=fetch_result.redirect_chain,
            is_shortened_url=fetch_result.is_shortened_url,

            analysis_timestamp=now_iso,
            analysis_status="BLOCKED",

            http_status_code=fetch_result.status_code,

            error_code=restriction,
            error_message=message,

            # URL-derived information is retained.
            # Product and seller information remains unavailable.
            extracted_data=ExtractedProductData(

                domain={
                    "value": final_domain,
                    "status": "AVAILABLE" if final_domain else "UNAVAILABLE",
                    "source_method": "URL parsing",
                    "source_url": final_url,
                    "retrieval_timestamp": now_iso,
                    "is_derived": True,
                    "uncertainty_note": (
                        "The domain was identified from the resolved URL. "
                        "This does not verify merchant identity or legitimacy."
                    ),
                },

                is_https=(
                    parsed_final_url.scheme.lower() == "https"
                ),
            ),

            has_sufficient_evidence=False,
            risk_score=None,

            risk_category=RiskCategory.INSUFFICIENT_EVIDENCE,

            risk_summary=(
                "The website restricted automated inspection. "
                "Product and seller risk cannot be fully assessed. "
                "Independent URL security checks are provided separately."
            ),

            signals=[],

            precautions=[

                Precaution(
                    level="ADVISORY",
                    title="Access restriction is not proof of fraud",
                    description=(
                        "A CAPTCHA or access restriction does not mean "
                        "that the website or product is fraudulent."
                    ),
                ),

                Precaution(
                    level="WARNING",
                    title="Verify the seller independently",
                    description=(
                        "Check the seller's identity, reputation, "
                        "and return policy before purchasing."
                    ),
                ),

                Precaution(
                    level="WARNING",
                    title="Protect your payment information",
                    description=(
                        "Avoid entering payment information on unfamiliar "
                        "websites until their legitimacy is verified."
                    ),
                ),

            ],

            access_restricted_info=AccessRestrictedInfo(

                is_restricted=True,

                restriction_type=restriction,

                explanation=message,

                legitimately_retrieved_fields=[
                    "Submitted URL",
                    "Final URL",
                    "HTTP status",
                    "Domain",
                    "HTTPS status",
                ],

                unavailable_fields=[
                    "Product title",
                    "Product price",
                    "Seller identity",
                    "Product specifications",
                    "Customer reviews",
                    "Product rating",
                ],

                fraud_disclaimer=(
                    "An access restriction does not mean that a website "
                    "or product is fraudulent."
                ),
            ),

            methodology_notes=[
                "The website presented an access restriction or security challenge.",
                "ShopShield AI respects website security protections.",
                "No CAPTCHA or anti-bot protection was bypassed.",
                "Independent URL security analysis was performed separately.",
                "The final domain was extracted from the resolved URL.",
                "Unavailable product information was not fabricated.",
                "Product risk scoring was skipped because sufficient evidence was unavailable.",
            ],

            limitations_disclaimer=DISCLAIMER_TEXT,
        )

    # ========================================================
    # STEP 7: EXTRACT PRODUCT INFORMATION
    # ========================================================

    extracted_data = extract_product_data(
        fetch_result.html_content,
        fetch_result.final_url,
    )

    # ========================================================
    # STEP 8: RE-RUN LINK SECURITY WITH REDIRECT CHAIN
    # ========================================================

    if (
        fetch_result.redirect_chain
        and len(fetch_result.redirect_chain) > 1
    ):

        try:

            link_security = analyze_link_security(
                submitted_url=raw_url,
                validated_url=fetch_result.final_url or validated_url,
                resolved_ips=resolved_ips,
                redirect_chain=fetch_result.redirect_chain,
                threat_intelligence=threat_intel_results,
            )

        except Exception:
            # Keep the original security assessment.
            pass

    # ========================================================
    # STEP 9: SHOPPING SCAM-PATTERN DETECTION
    # ========================================================

    page_text = BeautifulSoup(
        fetch_result.html_content or "",
        "html.parser",
    ).get_text(" ", strip=True)

    scam_signals, _ = run_scam_detection(
        extracted_data,
        page_text,
        fetch_result.final_url or validated_url,
    )

    # ========================================================
    # STEP 10: ASSESS PRODUCT AND SELLER RISK
    # ========================================================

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
        evidence_explorer,
    ) = assess_risk(
        extracted_data,
        fetch_result.final_url or validated_url,
        additional_signals=scam_signals,
    )

    analysis_status = (
        "SUCCESS"
        if has_sufficient
        else "INSUFFICIENT_EVIDENCE"
    )

    # ========================================================
    # STEP 11: RETURN COMPLETE ANALYSIS
    # ========================================================

    return AnalyzeResponse(

        submitted_url=raw_url,
        final_url=fetch_result.final_url,

        # Independent link-security assessment.
        link_security=link_security,

        redirect_chain=fetch_result.redirect_chain,
        is_shortened_url=fetch_result.is_shortened_url,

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

        evidence_explorer=evidence_explorer,

        methodology_notes=methodology_notes,

        limitations_disclaimer=DISCLAIMER_TEXT,
    )