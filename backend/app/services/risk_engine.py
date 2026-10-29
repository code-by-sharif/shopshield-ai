from typing import List, Tuple, Optional
from urllib.parse import urlparse
from backend.app.models.schemas import (
    ExtractedProductData,
    ExtractionStatus,
    RiskSignal,
    SignalOutcome,
    RiskCategory,
    Precaution,
)

def evaluate_evidence_sufficiency(data: ExtractedProductData) -> Tuple[bool, str]:
    """
    Determines whether the extracted page data contains sufficient genuine evidence
    to compute a meaningful risk score without fabricating conclusions.
    """
    has_title = data.title.status == ExtractionStatus.AVAILABLE and bool(data.title.value)
    has_price = data.price.status == ExtractionStatus.AVAILABLE and bool(data.price.value)
    has_seller = data.seller.status == ExtractionStatus.AVAILABLE and bool(data.seller.value)
    has_structured = data.has_structured_data
    has_reviews = (
        data.review_count.status == ExtractionStatus.AVAILABLE or
        data.rating.status == ExtractionStatus.AVAILABLE
    )

    if not has_title:
        return False, "The target page did not contain a readable product title or main product identifier."

    supporting_evidence_count = sum([has_price, has_seller, has_structured, has_reviews])

    if supporting_evidence_count < 2:
        return (
            False,
            f"Insufficient product signals extracted (found {supporting_evidence_count} of 4 supporting attributes: "
            f"Price={has_price}, Seller={has_seller}, Structured Schema={has_structured}, Reviews={has_reviews}). "
            "A reliable risk score cannot be calculated without sufficient baseline evidence."
        )

    return True, "Sufficient verified product attributes are available to perform deterministic risk evaluation."

def assess_risk(
    data: ExtractedProductData,
    submitted_url: str
) -> Tuple[bool, Optional[int], RiskCategory, str, List[RiskSignal], List[Precaution], List[str]]:
    """
    Deterministic rule-based risk evaluation engine.
    Calculates score only when sufficient evidence exists.
    Returns:
    (has_sufficient_evidence, risk_score, risk_category, risk_summary, signals, precautions, methodology_notes)
    """
    signals: List[RiskSignal] = []
    precautions: List[Precaution] = []
    methodology_notes: List[str] = [
        "Rule-based deterministic scoring model (MVP v1.0).",
        "Base score starts at 50 (neutral). Signals apply positive (risk reduction) or negative (risk addition) deltas.",
        "Score scale: 0-30 = LOW_RISK, 31-60 = MEDIUM_RISK, 61-100 = HIGH_RISK.",
        "Missing attributes are flagged as unverified but never treated as definitive proof of malicious fraud.",
    ]

    parsed_url = urlparse(submitted_url)
    domain = parsed_url.netloc.lower()

    # --- Signal 1: Transport Layer Security (HTTPS) ---
    if data.is_https:
        signals.append(
            RiskSignal(
                signal_id="SEC-01",
                signal_name="Encrypted Transport (HTTPS)",
                category="TECHNICAL_SECURITY",
                outcome=SignalOutcome.PASS,
                score_impact=-15,
                evidence="URL protocol is 'https://'.",
                explanation="Page uses TLS/SSL transport encryption, protecting credentials and payment data in transit from eavesdropping.",
                data_source="URL Scheme Validation",
                limitations="HTTPS proves only that transport is encrypted; it does not guarantee merchant business legitimacy or financial solvency."
            )
        )
    else:
        signals.append(
            RiskSignal(
                signal_id="SEC-01",
                signal_name="Insecure Transport (HTTP)",
                category="TECHNICAL_SECURITY",
                outcome=SignalOutcome.DANGER,
                score_impact=+35,
                evidence="URL protocol is unencrypted 'http://'.",
                explanation="Page does not provide encrypted communication. Sensitive checkout information and personal data can be intercepted by third parties.",
                data_source="URL Scheme Validation",
                limitations="Some informational catalogs use HTTP, but modern e-commerce checkouts strictly require HTTPS."
            )
        )
        precautions.append(
            Precaution(
                level="CRITICAL",
                title="Do Not Enter Sensitive Data",
                description="This page uses unencrypted HTTP. Never enter passwords, credit card numbers, or personal identifying information."
            )
        )

    # --- Signal 2: Domain Structure & TLD Analysis ---
    subdomain_parts = domain.split(".")
    has_excessive_subdomains = len(subdomain_parts) > 4
    has_hyphen_spam = domain.count("-") >= 3

    if has_excessive_subdomains or has_hyphen_spam:
        signals.append(
            RiskSignal(
                signal_id="DOM-01",
                signal_name="Anomalous Domain Structure",
                category="TECHNICAL_SECURITY",
                outcome=SignalOutcome.WARNING,
                score_impact=+20,
                evidence=f"Hostname '{domain}' contains {len(subdomain_parts)} levels or {domain.count('-')} hyphens.",
                explanation="Complex subdomain chaining and excessive hyphens are frequently observed in disposable phishing or temporary affiliate landers.",
                data_source="Hostname Structural Heuristics",
                limitations="Some large multi-tenant platforms also use deep subdomains."
            )
        )
        precautions.append(
            Precaution(
                level="WARNING",
                title="Verify Domain Authenticity",
                description="Check the root domain carefully to make sure you are not on a spoofed or lookalike domain."
            )
        )
    else:
        signals.append(
            RiskSignal(
                signal_id="DOM-01",
                signal_name="Standard Domain Structure",
                category="TECHNICAL_SECURITY",
                outcome=SignalOutcome.PASS,
                score_impact=-5,
                evidence=f"Hostname '{domain}' exhibits standard naming structure.",
                explanation="Hostname conforms to conventional e-commerce domain hierarchy without deceptive subdomain chaining.",
                data_source="Hostname Structural Heuristics",
                limitations="Standard domain structure does not alone confirm business legitimacy."
            )
        )

    # --- Signal 3: Schema.org Structured Metadata Quality ---
    if data.has_structured_data:
        types_str = ", ".join(data.raw_ld_types) if data.raw_ld_types else "Product"
        signals.append(
            RiskSignal(
                signal_id="META-01",
                signal_name="Standardized Product Catalog Markup",
                category="CONTENT_INTEGRITY",
                outcome=SignalOutcome.PASS,
                score_impact=-10,
                evidence=f"Structured JSON-LD Schema detected (Types: {types_str}).",
                explanation="Merchant implements machine-readable Schema.org markup conforming to standardized e-commerce indexing specifications.",
                data_source="HTML JSON-LD Parser",
                limitations="Structured metadata can be placed on any website and does not prove order fulfillment capability."
            )
        )
    else:
        signals.append(
            RiskSignal(
                signal_id="META-01",
                signal_name="Missing Structured Product Schema",
                category="CONTENT_INTEGRITY",
                outcome=SignalOutcome.INFO,
                score_impact=+5,
                evidence="No JSON-LD or Schema.org Product markup detected.",
                explanation="The page lacks standard e-commerce structured catalog tags. Extraction relied entirely on generic HTML heuristics.",
                data_source="HTML JSON-LD Parser",
                limitations="Smaller boutique or custom-built shops often omit schema tags without being malicious."
            )
        )

    # --- Signal 4: Pricing Transparency ---
    if data.price.status == ExtractionStatus.AVAILABLE and data.price.value:
        curr_text = f" ({data.currency.value})" if data.currency.status == ExtractionStatus.AVAILABLE and data.currency.value else ""
        signals.append(
            RiskSignal(
                signal_id="PRC-01",
                signal_name="Transparent Pricing",
                category="PRICING_CLARITY",
                outcome=SignalOutcome.PASS,
                score_impact=-10,
                evidence=f"Extracted price: {data.price.value}{curr_text} via {data.price.source_method}.",
                explanation="Product displays an explicit purchase price and clear metadata.",
                data_source=data.price.source_method,
                limitations="Listing price does not guarantee absence of hidden checkout fees or currency conversion surcharges."
            )
        )
    else:
        signals.append(
            RiskSignal(
                signal_id="PRC-01",
                signal_name="Unstated or Ambiguous Pricing",
                category="PRICING_CLARITY",
                outcome=SignalOutcome.WARNING,
                score_impact=+15,
                evidence="Could not extract verified price or currency attributes from public page metadata.",
                explanation="Purchase pages without explicit structured pricing may obscure final costs, dynamic currency adjustments, or subscription commitments.",
                data_source="Price Extraction Heuristics",
                limitations="Client-side dynamic price rendering (JavaScript) may prevent automated extraction."
            )
        )
        precautions.append(
            Precaution(
                level="ADVISORY",
                title="Inspect Total Checkout Cost",
                description="Double-check the cart and final payment screen for unexpected handling fees, currency conversions, or subscription opt-ins."
            )
        )

    # --- Signal 5: Merchant / Brand Identity Transparency ---
    if data.seller.status == ExtractionStatus.AVAILABLE and data.seller.value:
        signals.append(
            RiskSignal(
                signal_id="ID-01",
                signal_name="Identifiable Seller or Brand",
                category="IDENTITY_TRANSPARENCY",
                outcome=SignalOutcome.PASS,
                score_impact=-10,
                evidence=f"Extracted brand/seller: '{data.seller.value}' via {data.seller.source_method}.",
                explanation="The listing declares a specific merchant or brand identity in its structured metadata.",
                data_source=data.seller.source_method,
                limitations="A declared brand name does not verify that the current store is an authorized reseller."
            )
        )
    else:
        signals.append(
            RiskSignal(
                signal_id="ID-01",
                signal_name="Unspecified Merchant Identity",
                category="IDENTITY_TRANSPARENCY",
                outcome=SignalOutcome.WARNING,
                score_impact=+15,
                evidence="No seller, brand, or manufacturer attribute declared in page metadata.",
                explanation="Anonymous or unspecified merchant listings carry higher counterparty risk because buyer recourse is unclear in the event of non-delivery.",
                data_source="Identity Extraction Heuristics",
                limitations="Some single-product DTC storefronts embed brand names only as graphic logos rather than text metadata."
            )
        )
        precautions.append(
            Precaution(
                level="WARNING",
                title="Inspect Merchant Contact & Legal Details",
                description="Locate the store's physical address, registered company number, and direct contact email before purchasing."
            )
        )

    # --- Signal 6: Social Proof & Review History ---
    has_reviews = data.review_count.status == ExtractionStatus.AVAILABLE and data.review_count.value
    has_rating = data.rating.status == ExtractionStatus.AVAILABLE and data.rating.value

    if has_reviews or has_rating:
        rev_count_val = data.review_count.value or "Not specified"
        rating_val = data.rating.value or "Not specified"
        signals.append(
            RiskSignal(
                signal_id="SOC-01",
                signal_name="Customer Feedback Available",
                category="SOCIAL_PROOF",
                outcome=SignalOutcome.PASS,
                score_impact=-10,
                evidence=f"Rating: {rating_val}, Total Reviews: {rev_count_val}.",
                explanation="The listing includes public customer reviews or aggregate rating metadata.",
                data_source="Review Extraction Metadata",
                limitations="Public ratings can occasionally be influenced by fake reviews; independent verification is advised for unfamiliar sellers."
            )
        )
    else:
        signals.append(
            RiskSignal(
                signal_id="SOC-01",
                signal_name="No Customer Reviews Detected",
                category="SOCIAL_PROOF",
                outcome=SignalOutcome.INFO,
                score_impact=+10,
                evidence="No customer review count or aggregate rating detected in page markup.",
                explanation="Listing has no verified public review history on this page. Unreviewed listings present higher uncertainty for buyers.",
                data_source="Review Extraction Metadata",
                limitations="Absence of reviews does not indicate fraud; newly launched authentic products also start with zero reviews."
            )
        )
        precautions.append(
            Precaution(
                level="ADVISORY",
                title="Check Independent Review Platforms",
                description="Search for the merchant on Trustpilot, Reddit, or consumer protection forums to check authentic customer experiences."
            )
        )

    # General best-practice precaution
    precautions.append(
        Precaution(
            level="ADVISORY",
            title="Use Protected Payment Options",
            description="Always pay using credit cards with fraud/chargeback protection or PayPal Goods & Services. Avoid wire transfers, gift cards, or crypto."
        )
    )

    # --- Evidence Sufficiency Check ---
    is_sufficient, sufficiency_reason = evaluate_evidence_sufficiency(data)

    if not is_sufficient:
        return (
            False,
            None,
            RiskCategory.INSUFFICIENT_EVIDENCE,
            f"Insufficient data for a reliable assessment. {sufficiency_reason}",
            signals,
            precautions,
            methodology_notes
        )

    # Calculate deterministic score
    current_score = 50
    for s in signals:
        current_score += s.score_impact

    # Clamp score between 0 and 100
    final_score = max(0, min(100, current_score))

    if final_score <= 30:
        category = RiskCategory.LOW_RISK
        summary = (
            f"Low Risk (Score: {final_score}/100). The page exhibits multiple verifiable trust signals, "
            "including secure transport, structured catalog data, and explicit pricing. Follow standard purchasing precautions."
        )
    elif final_score <= 60:
        category = RiskCategory.MEDIUM_RISK
        summary = (
            f"Medium Risk (Score: {final_score}/100). Several critical merchant or pricing attributes could not be fully verified, "
            "or technical signals warrant buyer attention. Proceed with cautious verification before purchasing."
        )
    else:
        category = RiskCategory.HIGH_RISK
        summary = (
            f"High Risk (Score: {final_score}/100). Significant risk indicators detected, such as insecure transport, "
            "domain anomalies, or severe lack of merchant transparency. Extreme caution recommended."
        )

    return True, final_score, category, summary, signals, precautions, methodology_notes
