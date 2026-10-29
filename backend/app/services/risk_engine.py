from typing import List, Tuple, Optional
from urllib.parse import urlparse
from backend.app.models.schemas import (
    ExtractedProductData,
    ExtractionStatus,
    RiskSignal,
    SignalOutcome,
    RiskCategory,
    Precaution,
    PurchaseRecommendation,
    DecisionRecommendation,
    TrustAssessment,
    CustomerSatisfactionAssessment,
    ValueForMoneyAssessment,
    ProductQualityAssessment,
    SellerAssessment,
)

def evaluate_evidence_sufficiency(data: ExtractedProductData) -> Tuple[bool, str]:
    """
    Determines whether the extracted page data contains sufficient genuine evidence
    to compute a meaningful risk score and purchase recommendation.
    """
    has_title = data.title.status == ExtractionStatus.AVAILABLE and bool(data.title.value)
    has_price = data.price.status == ExtractionStatus.AVAILABLE and bool(data.price.value)
    has_seller = data.seller.status == ExtractionStatus.AVAILABLE and bool(data.seller.value)
    has_brand = data.brand.status == ExtractionStatus.AVAILABLE and bool(data.brand.value)
    has_structured = data.has_structured_data
    has_reviews = (
        data.review_count.status == ExtractionStatus.AVAILABLE or
        data.rating.status == ExtractionStatus.AVAILABLE
    )

    if not has_title:
        return False, "The target page did not contain a readable product title or main product identifier."

    supporting_evidence_count = sum([has_price, (has_seller or has_brand), has_structured, has_reviews])

    if supporting_evidence_count < 2:
        return (
            False,
            f"Insufficient product signals extracted (found {supporting_evidence_count} of 4 supporting attributes: "
            f"Price={has_price}, Seller/Brand={has_seller or has_brand}, Structured Schema={has_structured}, Reviews={has_reviews}). "
            "A reliable risk score cannot be calculated without sufficient baseline evidence."
        )

    return True, "Sufficient verified product attributes are available to perform deterministic risk evaluation."

def build_trust_assessment(
    has_sufficient_evidence: bool,
    risk_score: Optional[int],
    signals: List[RiskSignal],
    data: ExtractedProductData
) -> TrustAssessment:
    """
    Builds the Trust Assessment section (0-100 Trust Score).
    Trust score is calculated as 100 - risk_score.
    """
    supporting: List[str] = []
    negative: List[str] = []
    unverified: List[str] = []

    for s in signals:
        if s.outcome == SignalOutcome.PASS:
            supporting.append(f"{s.signal_name}: {s.evidence}")
        elif s.outcome in (SignalOutcome.WARNING, SignalOutcome.DANGER):
            negative.append(f"{s.signal_name}: {s.explanation}")

    # Track unverified fields
    if data.price.status != ExtractionStatus.AVAILABLE:
        unverified.append("Listed Price & Currency")
    if data.seller.status != ExtractionStatus.AVAILABLE:
        unverified.append("Merchant / Seller Identity")
    if data.rating.status != ExtractionStatus.AVAILABLE:
        unverified.append("Customer Rating")
    if data.review_count.status != ExtractionStatus.AVAILABLE:
        unverified.append("Verified Review Count")
    if data.warranty.status != ExtractionStatus.AVAILABLE:
        unverified.append("Explicit Warranty Terms")
    if data.return_policy.status != ExtractionStatus.AVAILABLE:
        unverified.append("Return / Refund Window")

    if not has_sufficient_evidence or risk_score is None:
        return TrustAssessment(
            trust_score=None,
            status="INSUFFICIENT_EVIDENCE",
            interpretation="Trust score withheld due to insufficient verifiable product signals.",
            supporting_evidence=supporting,
            negative_evidence=negative,
            unverified_fields=unverified,
            methodology="Trust score is calculated as (100 - Risk Score) on a 0-100 scale, enabled only when essential evidence is verified.",
            limitations="Without baseline product data, generating a numerical trust score would be speculative and inaccurate."
        )

    trust_score = max(0, min(100, 100 - risk_score))
    
    if trust_score >= 70:
        status = "HIGH_TRUST"
        interpretation = f"High Trust ({trust_score}/100) — Strong transparency signals detected, including encrypted transport, verifiable catalog data, and explicit pricing."
    elif trust_score >= 40:
        status = "MODERATE_TRUST"
        interpretation = f"Moderate Trust ({trust_score}/100) — Essential product data was verified, but unverified seller or review signals warrant cautious buyer inspection."
    else:
        status = "LOW_TRUST"
        interpretation = f"Low Trust ({trust_score}/100) — Significant technical or transparency concerns detected (e.g. unencrypted transport or anomalous domain structure)."

    return TrustAssessment(
        trust_score=trust_score,
        status=status,
        interpretation=interpretation,
        supporting_evidence=supporting,
        negative_evidence=negative,
        unverified_fields=unverified,
        methodology="Trust Score = 100 - Deterministic Risk Index. Derived entirely from verified page signals, never fabricated.",
        limitations="A high trust score reflects verifiable data transparency on the web page; it does not guarantee customer service satisfaction or product durability."
    )

def build_customer_satisfaction(data: ExtractedProductData) -> CustomerSatisfactionAssessment:
    """
    Evaluates customer satisfaction based solely on actual extracted ratings & reviews.
    Never invents sentiment or sample reviews.
    """
    rating_val = data.rating.value if data.rating.status == ExtractionStatus.AVAILABLE else None
    review_val = data.review_count.value if data.review_count.status == ExtractionStatus.AVAILABLE else None

    # Try parsing review count as integer
    review_count_num = None
    if review_val:
        try:
            cleaned_num = ''.join(c for c in str(review_val) if c.isdigit())
            if cleaned_num:
                review_count_num = int(cleaned_num)
        except ValueError:
            pass

    if rating_val and review_val:
        summary = f"Reported customer rating is {rating_val}/5 across {review_val} customer reviews on this page."
        status = "AVAILABLE"
        if review_count_num is not None and review_count_num >= 30:
            rel_status = "SUFFICIENT_SAMPLE"
            rel_exp = f"Sample size of {review_val} reviews provides a statistically observable customer feedback base on this storefront."
        else:
            rel_status = "LIMITED_SAMPLE"
            rel_exp = f"Sample size ({review_val} reviews) is small; aggregate score may be sensitive to a few individual opinions."
    elif rating_val:
        summary = f"Reported customer rating is {rating_val}/5, but total review count was not specified."
        status = "RATING_ONLY"
        rel_status = "UNKNOWN_SAMPLE_SIZE"
        rel_exp = "Without an explicit review count, the statistical weight of this rating cannot be confirmed."
    else:
        summary = "No customer reviews or aggregate star ratings were detected in public page markup."
        status = "NO_REVIEWS"
        rel_status = "UNABLE_TO_ASSESS"
        rel_exp = "Unable to assess review reliability or aggregate customer sentiment because no reviews exist on this page."

    disclaimer = (
        "Customer ratings represent feedback reported by the storefront or merchant. "
        "ShopShield AI does not independently verify order fulfillment, nor claim to detect fake reviews without order-level audit logs."
    )

    return CustomerSatisfactionAssessment(
        rating_value=rating_val,
        review_count=review_val,
        status=status,
        summary=summary,
        review_reliability_status=rel_status,
        review_reliability_explanation=rel_exp,
        disclaimer=disclaimer
    )

def build_value_for_money(data: ExtractedProductData) -> ValueForMoneyAssessment:
    """
    Transparent value for money assessment.
    Declares insufficient comparison data unless credible public reference data exists.
    Never invents competitor prices or fake comparison graphs.
    """
    price_val = data.price.value if data.price.status == ExtractionStatus.AVAILABLE else None
    curr_val = data.currency.value if data.currency.status == ExtractionStatus.AVAILABLE else ""
    price_text = f"{price_val} {curr_val}".strip() if price_val else None

    return ValueForMoneyAssessment(
        status="INSUFFICIENT_COMPARISON_DATA",
        summary="Insufficient comparison data to determine price competitiveness.",
        explanation=(
            "ShopShield AI strictly prohibits fabricating competitor prices or market averages. "
            "Cross-retailer benchmark pricing for this specific SKU is not accessible via public unauthenticated metadata. "
            "Shoppers should manually cross-reference this listed price against authorized distributor catalogs."
        ),
        listed_price_text=price_text,
        reference_data_available=False
    )

def build_quality_assessment(data: ExtractedProductData) -> ProductQualityAssessment:
    """
    Assesses product quality from available specifications, materials, and warranty.
    Distinguishes manufacturer claims from laboratory testing.
    """
    specs = data.specifications
    warranty_val = data.warranty.value if data.warranty.status == ExtractionStatus.AVAILABLE else None
    
    # Check for materials in specs
    materials_val = None
    for s in specs:
        if any(w in s.name.lower() for w in ["material", "fabric", "composition"]):
            materials_val = s.value
            break

    if specs or warranty_val or data.page_description.value:
        status = "EXTRACTED_SPECIFICATIONS"
        summary = f"Discovered {len(specs)} technical specification(s)"
        if warranty_val:
            summary += f" and declared warranty ({warranty_val})."
        else:
            summary += ". Warranty terms were not specified."
    else:
        status = "INSUFFICIENT_EVIDENCE"
        summary = "Quality cannot be reliably assessed from public listing metadata alone."

    distinction_note = (
        "All specifications, materials, and warranty statements reflect manufacturer-provided marketing claims. "
        "ShopShield AI does not conduct physical laboratory testing and does not infer durability solely from listed attributes or star ratings."
    )

    return ProductQualityAssessment(
        status=status,
        summary=summary,
        materials=materials_val,
        warranty=warranty_val,
        certifications=[],
        specifications=specs,
        distinction_note=distinction_note
    )

def build_seller_assessment(data: ExtractedProductData, domain: str) -> SellerAssessment:
    """
    Assesses seller identity, separating marketplace platform from individual vendor.
    """
    seller_name = data.seller.value if data.seller.status == ExtractionStatus.AVAILABLE else None
    brand_name = data.brand.value if data.brand.status == ExtractionStatus.AVAILABLE else None

    # Check if direct brand storefront
    domain_clean = domain.replace("www.", "")
    is_direct = False
    if brand_name and brand_name.lower().replace(" ", "") in domain_clean.lower().replace("-", ""):
        is_direct = True

    if is_direct:
        seller_type = "DIRECT_BRAND_STOREFRONT"
        summary = f"Listing appears on the direct storefront of brand '{brand_name}' ({domain})."
    elif seller_name:
        seller_type = "MERCHANT_IDENTIFIED"
        summary = f"Merchant identified as '{seller_name}' operating on domain '{domain}'."
    else:
        seller_type = "UNDETERMINED"
        summary = f"Operating host is '{domain}'. Specific merchant or vendor entity is not declared in page metadata."

    identity_status = "VERIFIED_DECLARED" if (seller_name or brand_name) else "UNSTATED"

    distinction_note = (
        f"Domain host '{domain}' represents the hosting web platform. "
        "If purchasing from a third-party seller on a multi-vendor marketplace, verify the specific vendor's return policy and ratings."
    )

    return SellerAssessment(
        marketplace_host=domain,
        seller_name=seller_name or brand_name,
        seller_type=seller_type,
        identity_status=identity_status,
        summary=summary,
        distinction_note=distinction_note
    )

def build_purchase_recommendation(
    has_sufficient_evidence: bool,
    risk_score: Optional[int],
    signals: List[RiskSignal],
    data: ExtractedProductData
) -> DecisionRecommendation:
    """
    Deterministic rule-based purchase recommendation.
    Outputs BUY, BUY_WITH_CAUTION, AVOID, or INSUFFICIENT_INFORMATION.
    Strictly adheres to:
    - INSUFFICIENT_INFORMATION when insufficient evidence.
    - AVOID requires strong verifiable evidence of material risk (e.g. Insecure HTTP, deceptive domain). Missing metadata alone NEVER causes AVOID.
    - BUY requires low risk (<=30), HTTPS, clear price, and identified seller.
    - BUY_WITH_CAUTION explains unresolved concerns.
    """
    if not has_sufficient_evidence or risk_score is None:
        return DecisionRecommendation(
            verdict=PurchaseRecommendation.INSUFFICIENT_INFORMATION,
            headline="Insufficient Information to Support a Purchase Decision",
            explanation="The target page does not expose enough verified product, pricing, or merchant signals to formulate a responsible purchase recommendation.",
            supporting_reasons=["Public metadata extraction was incomplete or restricted by the server."],
            unresolved_concerns=["Missing baseline product parameters (title, price, or merchant identity)."]
        )

    # Check for strong, material risks that justify AVOID
    has_insecure_http = not data.is_https
    has_deceptive_domain = any(s.signal_id == "DOM-01" and s.outcome == SignalOutcome.WARNING for s in signals)
    danger_signals = [s for s in signals if s.outcome == SignalOutcome.DANGER]

    if has_insecure_http or danger_signals:
        reasons = [s.explanation for s in danger_signals]
        if has_insecure_http and not any("HTTP" in r for r in reasons):
            reasons.append("Page uses unencrypted HTTP transport; checkout and payment information are susceptible to interception.")

        return DecisionRecommendation(
            verdict=PurchaseRecommendation.AVOID,
            headline="AVOID — Material Security or Transaction Risk Detected",
            explanation="Verifiable technical evidence indicates elevated risk that could compromise payment credentials or transaction security.",
            supporting_reasons=reasons,
            unresolved_concerns=["Do not submit financial or sensitive personal information to this website."]
        )

    # Check criteria for BUY (Low risk, HTTPS, clear price, clear seller, no high risk signals)
    has_price = data.price.status == ExtractionStatus.AVAILABLE and bool(data.price.value)
    has_seller_or_brand = (
        (data.seller.status == ExtractionStatus.AVAILABLE and bool(data.seller.value)) or
        (data.brand.status == ExtractionStatus.AVAILABLE and bool(data.brand.value))
    )
    has_schema = data.has_structured_data

    has_reviews = (
        (data.review_count.status == ExtractionStatus.AVAILABLE and bool(data.review_count.value)) or
        (data.rating.status == ExtractionStatus.AVAILABLE and bool(data.rating.value))
    )

    if risk_score <= 30 and has_price and has_seller_or_brand and has_reviews:
        supporting = [
            "Encrypted HTTPS transport protects checkout data.",
            f"Explicit listed price ({data.price.value} {data.currency.value or ''}) declared in page markup.",
            f"Identifiable merchant or brand ('{data.seller.value or data.brand.value}')."
        ]
        if has_schema:
            supporting.append("Standard Schema.org structured catalog integration detected.")
        if data.review_count.status == ExtractionStatus.AVAILABLE:
            supporting.append(f"Public customer feedback verified ({data.review_count.value} reviews).")

        return DecisionRecommendation(
            verdict=PurchaseRecommendation.BUY,
            headline="BUY — Verified Transparency & Low Risk Profile",
            explanation="The product page satisfies transparency benchmarks with encrypted transport, explicit pricing, and verifiable seller identity. Standard cautious online shopping practices apply.",
            supporting_reasons=supporting,
            unresolved_concerns=[]
        )

    # Otherwise: BUY WITH CAUTION (explain unresolved concerns)
    concerns: List[str] = []
    if not has_price:
        concerns.append("Price or currency is ambiguous or missing in public metadata; verify total cart price before paying.")
    if not has_seller_or_brand:
        concerns.append("Seller or brand identity is not explicitly declared; locate merchant contact information.")
    if data.review_count.status != ExtractionStatus.AVAILABLE:
        concerns.append("No customer reviews were detected on this page; cross-reference independent review platforms.")
    if data.warranty.status != ExtractionStatus.AVAILABLE:
        concerns.append("Warranty terms are not declared in public page text.")
    if data.return_policy.status != ExtractionStatus.AVAILABLE:
        concerns.append("Return or refund policy window is not explicitly stated.")
    if has_deceptive_domain:
        concerns.append("Hostname exhibits complex subdomain chaining or multiple hyphens.")

    supporting_cautious = ["Page uses encrypted HTTPS transport."]
    if has_price:
        supporting_cautious.append(f"Price is clearly stated ({data.price.value} {data.currency.value or ''}).")
    if has_seller_or_brand:
        supporting_cautious.append(f"Brand or seller is declared ('{data.seller.value or data.brand.value}').")

    return DecisionRecommendation(
        verdict=PurchaseRecommendation.BUY_WITH_CAUTION,
        headline="BUY WITH CAUTION — Unresolved Listing Attributes",
        explanation="The product page is accessible and uses secure transport, but several trust attributes remain unverified. Review the unresolved concerns before purchasing.",
        supporting_reasons=supporting_cautious,
        unresolved_concerns=concerns
    )

def assess_risk(
    data: ExtractedProductData,
    submitted_url: str
) -> Tuple[
    bool,
    Optional[int],
    RiskCategory,
    str,
    List[RiskSignal],
    List[Precaution],
    List[str],
    DecisionRecommendation,
    TrustAssessment,
    CustomerSatisfactionAssessment,
    ValueForMoneyAssessment,
    ProductQualityAssessment,
    SellerAssessment,
]:
    """
    Comprehensive Decision & Risk Evaluation Engine.
    Evaluates evidence sufficiency, deterministic risk signals, trust assessment,
    customer satisfaction, value for money, product quality, seller assessment,
    and the final purchase recommendation.
    """
    signals: List[RiskSignal] = []
    precautions: List[Precaution] = []
    methodology_notes: List[str] = [
        "Rule-based deterministic scoring model (Decision Assistant v2.0).",
        "Base score starts at 50 (neutral). Signals apply positive (risk reduction) or negative (risk addition) deltas.",
        "Score scale: 0-30 = LOW_RISK, 31-60 = MEDIUM_RISK, 61-100 = HIGH_RISK.",
        "Trust Score = (100 - Risk Score) on a 0-100 scale.",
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
    has_seller = data.seller.status == ExtractionStatus.AVAILABLE and data.seller.value
    has_brand = data.brand.status == ExtractionStatus.AVAILABLE and data.brand.value

    if has_seller or has_brand:
        ident_name = data.seller.value or data.brand.value
        ident_src = data.seller.source_method if has_seller else data.brand.source_method
        signals.append(
            RiskSignal(
                signal_id="ID-01",
                signal_name="Identifiable Seller or Brand",
                category="IDENTITY_TRANSPARENCY",
                outcome=SignalOutcome.PASS,
                score_impact=-10,
                evidence=f"Extracted brand/seller: '{ident_name}' via {ident_src}.",
                explanation="The listing declares a specific merchant or brand identity in its structured metadata.",
                data_source=ident_src,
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

    # Generate specialized assessment modules
    satisfaction_assessment = build_customer_satisfaction(data)
    value_assessment = build_value_for_money(data)
    quality_assessment = build_quality_assessment(data)
    seller_assessment = build_seller_assessment(data, domain)

    if not is_sufficient:
        trust_assessment = build_trust_assessment(False, None, signals, data)
        recommendation = build_purchase_recommendation(False, None, signals, data)
        return (
            False,
            None,
            RiskCategory.INSUFFICIENT_EVIDENCE,
            f"Insufficient data for a reliable assessment. {sufficiency_reason}",
            signals,
            precautions,
            methodology_notes,
            recommendation,
            trust_assessment,
            satisfaction_assessment,
            value_assessment,
            quality_assessment,
            seller_assessment,
        )

    # Calculate deterministic score
    current_score = 50
    for s in signals:
        current_score += s.score_impact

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

    trust_assessment = build_trust_assessment(True, final_score, signals, data)
    recommendation = build_purchase_recommendation(True, final_score, signals, data)

    return (
        True,
        final_score,
        category,
        summary,
        signals,
        precautions,
        methodology_notes,
        recommendation,
        trust_assessment,
        satisfaction_assessment,
        value_assessment,
        quality_assessment,
        seller_assessment,
    )
