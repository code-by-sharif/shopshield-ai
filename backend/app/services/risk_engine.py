import re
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
    EvidenceFinding,
)


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def is_available(field) -> bool:
    """Check whether an extracted field contains usable data."""
    return (
        field is not None
        and field.status == ExtractionStatus.AVAILABLE
        and bool(field.value)
    )


def parse_review_count(value) -> Optional[int]:
    """Convert review counts such as 1,200, 1.2K and 2M to integers."""

    if value is None:
        return None

    text = str(value).strip().upper().replace(",", "")

    match = re.search(r"(\d+(?:\.\d+)?)\s*([KMB]?)", text)

    if not match:
        return None

    try:
        number = float(match.group(1))

        multiplier = {
            "": 1,
            "K": 1_000,
            "M": 1_000_000,
            "B": 1_000_000_000,
        }.get(match.group(2), 1)

        return int(number * multiplier)

    except (ValueError, TypeError):
        return None


# ============================================================
# 1. EVIDENCE SUFFICIENCY
# ============================================================

def evaluate_evidence_sufficiency(
    data: ExtractedProductData,
) -> Tuple[bool, str]:
    """
    Determines whether enough product listing information
    exists to perform a basic listing-risk assessment.

    IMPORTANT:
    This does not establish merchant legitimacy.
    The extracted attributes may originate from the same website.
    """

    has_title = is_available(data.title)
    has_price = is_available(data.price)
    has_seller = is_available(data.seller)
    has_product_schema = data.has_product_structured_data

    has_reviews = (
        is_available(data.review_count)
        or is_available(data.rating)
    )

    if not has_title:
        return (
            False,
            "The target page did not contain a readable product title.",
        )

    evidence_count = sum([
        has_price,
        has_seller,
        has_product_schema,
        has_reviews,
    ])

    if evidence_count < 2:
        return (
            False,
            (
                f"Insufficient product listing information "
                f"(found {evidence_count} of 4 attributes: "
                f"Price={has_price}, "
                f"Seller={has_seller}, "
                f"Product Schema={has_product_schema}, "
                f"Reviews={has_reviews}). "
                "A reliable listing-risk assessment cannot be completed."
            ),
        )

    return (
        True,
        (
            "Enough product listing attributes were extracted "
            "for a basic deterministic assessment. "
            "Independent merchant verification is not established."
        ),
    )


# ============================================================
# 2. TRUST ASSESSMENT
# ============================================================

def build_trust_assessment(
    has_sufficient_evidence: bool,
    risk_score: Optional[int],
    signals: List[RiskSignal],
    data: ExtractedProductData,
) -> TrustAssessment:
    """
    Does not generate a numerical trust score.

    Website-published information is not independent proof
    of merchant legitimacy or product authenticity.
    """

    observed = []
    negative = []
    unverified = []

    for signal in signals:

        if signal.outcome == SignalOutcome.PASS:
            observed.append(
                f"{signal.signal_name}: {signal.evidence}"
            )

        elif signal.outcome in (
            SignalOutcome.WARNING,
            SignalOutcome.DANGER,
        ):
            negative.append(
                f"{signal.signal_name}: {signal.explanation}"
            )

    if not is_available(data.price):
        unverified.append("Listed Price & Currency")

    if not is_available(data.seller):
        unverified.append("Merchant / Seller Identity")

    if not is_available(data.brand):
        unverified.append("Brand Identity")

    if not is_available(data.rating):
        unverified.append("Customer Rating")

    if not is_available(data.review_count):
        unverified.append("Reported Review Count")

    if not is_available(data.warranty):
        unverified.append("Explicit Warranty Terms")

    if not is_available(data.return_policy):
        unverified.append("Return / Refund Window")

    if not has_sufficient_evidence:
        interpretation = (
            "There is insufficient listing information for a "
            "meaningful assessment. Merchant trust has not been "
            "independently established."
        )
    else:
        interpretation = (
            "Merchant trust cannot currently be established through "
            "independent verification. Extracted information represents "
            "publicly declared listing data, not proof of seller "
            "legitimacy, product authenticity or reliable fulfilment."
        )

    return TrustAssessment(
        trust_score=None,
        status="NOT_INDEPENDENTLY_VERIFIED",
        interpretation=interpretation,
        supporting_evidence=observed,
        negative_evidence=negative,
        unverified_fields=unverified,
        methodology=(
            "No numerical trust score is generated. "
            "A defensible merchant trust assessment requires "
            "independent verification of the merchant and relevant claims."
        ),
        limitations=(
            "Website-published product information, HTTPS, seller "
            "declarations and customer feedback do not independently "
            "establish merchant legitimacy, product authenticity, "
            "seller authorization or successful order fulfilment."
        ),
    )


# ============================================================
# 3. CUSTOMER SATISFACTION
# ============================================================

def build_customer_satisfaction(
    data: ExtractedProductData,
) -> CustomerSatisfactionAssessment:

    rating_val = (
        data.rating.value if is_available(data.rating) else None
    )

    review_val = (
        data.review_count.value
        if is_available(data.review_count)
        else None
    )

    analyzed_count = len(data.customer_reviews)
    review_count_num = parse_review_count(review_val)

    if analyzed_count > 0:
        review_source = "Schema.org Review Markup"
    elif rating_val or review_val:
        review_source = "Aggregated Metadata"
    else:
        review_source = "None"

    if rating_val and review_val:

        summary = (
            f"Reported customer rating is {rating_val}/5 "
            f"across {review_val} reported reviews on this page."
        )

        status = "AVAILABLE"

        if review_count_num is not None and review_count_num >= 30:
            rel_status = "SUFFICIENT_SAMPLE"
            rel_exp = (
                f"The page reports {review_val} reviews. "
                "This is a larger reported feedback sample, "
                "but review authenticity has not been established."
            )
        else:
            rel_status = "LIMITED_SAMPLE"
            rel_exp = (
                f"The reported sample ({review_val} reviews) is limited "
                "or its size could not be reliably interpreted."
            )

    elif rating_val:

        summary = (
            f"Reported customer rating is {rating_val}/5, "
            "but total review count was not specified."
        )

        status = "RATING_ONLY"
        rel_status = "UNKNOWN_SAMPLE_SIZE"
        rel_exp = (
            "Without an explicit review count, "
            "the statistical weight of this rating cannot be confirmed."
        )

    elif review_val:

        summary = (
            f"The page reports {review_val} customer reviews, "
            "but no aggregate rating was extracted."
        )

        status = "REVIEW_COUNT_ONLY"
        rel_status = "UNKNOWN_RATING"
        rel_exp = (
            "A review count alone does not reveal whether "
            "customer experiences were positive or negative."
        )

    else:

        summary = (
            "No customer review count or aggregate rating "
            "was detected in the extracted public page data."
        )

        status = "NO_REVIEWS"
        rel_status = "UNABLE_TO_ASSESS"
        rel_exp = (
            "Customer satisfaction cannot be assessed "
            "without review or rating information."
        )

    disclaimer = (
        "Customer ratings represent information reported by "
        "the storefront or merchant. ShopShield AI does not "
        "independently verify order fulfilment or claim to detect "
        "fake reviews without appropriate verification evidence."
    )

    limitations = (
        f"Analyzed {analyzed_count} detailed review snippet(s) "
        "from public markup. Individual review authenticity "
        "cannot be confirmed without order verification records."
    )

    return CustomerSatisfactionAssessment(
        overall_published_rating=rating_val,
        reported_total_review_count=review_val,
        reviews_analyzed_count=analyzed_count,
        sample_reviews=data.customer_reviews,
        review_source=review_source,
        status=status,
        summary=summary,
        review_reliability_status=rel_status,
        review_reliability_explanation=rel_exp,
        review_analysis_limitations=limitations,
        disclaimer=disclaimer,
    )


# ============================================================
# 4. VALUE FOR MONEY
# ============================================================

def build_value_for_money(
    data: ExtractedProductData,
) -> ValueForMoneyAssessment:

    price_val = (
        data.price.value if is_available(data.price) else None
    )

    curr_val = (
        data.currency.value if is_available(data.currency) else ""
    )

    price_text = (
        f"{price_val} {curr_val}".strip()
        if price_val
        else None
    )

    return ValueForMoneyAssessment(
        status="INSUFFICIENT_COMPARISON_DATA",
        summary=(
            "Insufficient comparison data to determine "
            "price competitiveness."
        ),
        explanation=(
            "ShopShield AI does not fabricate competitor prices "
            "or market averages. A reliable value comparison requires "
            "comparable product specifications and credible "
            "cross-retailer pricing data."
        ),
        listed_price_text=price_text,
        reference_data_available=False,
    )


# ============================================================
# 5. PRODUCT QUALITY
# ============================================================

def build_quality_assessment(
    data: ExtractedProductData,
) -> ProductQualityAssessment:

    specs = data.specifications

    warranty_val = (
        data.warranty.value if is_available(data.warranty) else None
    )

    materials_val = None

    for spec in specs:
        if any(
            word in spec.name.lower()
            for word in ["material", "fabric", "composition"]
        ):
            materials_val = spec.value
            break

    has_description = is_available(data.page_description)

    if specs or warranty_val or has_description:

        status = "EXTRACTED_SPECIFICATIONS"

        summary = f"Discovered {len(specs)} technical specification(s)"

        if warranty_val:
            summary += f" and declared warranty ({warranty_val})."
        else:
            summary += ". Warranty terms were not specified."

    else:

        status = "INSUFFICIENT_EVIDENCE"

        summary = (
            "Quality cannot be reliably assessed "
            "from the available public listing data."
        )

    distinction_note = (
        "Specifications, materials and warranty statements reflect "
        "claims published by the manufacturer or seller. ShopShield AI "
        "does not conduct laboratory testing or independently establish "
        "product durability, authenticity or performance."
    )

    return ProductQualityAssessment(
        status=status,
        summary=summary,
        materials=materials_val,
        warranty=warranty_val,
        certifications=[],
        specifications=specs,
        distinction_note=distinction_note,
    )


# ============================================================
# 6. SELLER ASSESSMENT
# ============================================================

def build_seller_assessment(
    data: ExtractedProductData,
    domain: str,
) -> SellerAssessment:

    seller_name = (
        data.seller.value if is_available(data.seller) else None
    )

    brand_name = (
        data.brand.value if is_available(data.brand) else None
    )

    if seller_name:

        seller_type = "MERCHANT_IDENTIFIED"

        summary = (
            f"Seller declared as '{seller_name}' "
            f"on the host '{domain}'."
        )

        identity_status = "DECLARED_NOT_INDEPENDENTLY_VERIFIED"

    else:

        seller_type = "UNDETERMINED"

        summary = (
            f"The operating host is '{domain}'. "
            "The individual merchant or vendor was not identified "
            "in the extracted page data."
        )

        identity_status = "UNSTATED"

    distinction_note = (
        f"Website host: '{domain}'. "
        f"Declared brand: '{brand_name or 'Not available'}'. "
        f"Declared seller: '{seller_name or 'Not available'}'. "
        "A brand name and a website host do not independently "
        "establish the legal identity or authorization of a seller. "
        "Verify the vendor's details before purchasing."
    )

    return SellerAssessment(
        marketplace_host=domain,
        seller_name=seller_name,
        seller_type=seller_type,
        identity_status=identity_status,
        summary=summary,
        distinction_note=distinction_note,
    )


# ============================================================
# 7. PURCHASE RECOMMENDATION
# ============================================================

def build_purchase_recommendation(
    has_sufficient_evidence: bool,
    risk_score: Optional[int],
    signals: List[RiskSignal],
    data: ExtractedProductData,
) -> DecisionRecommendation:
    """
    BUY is deliberately disabled until independent merchant
    verification is integrated.

    Listing metadata alone cannot justify a BUY recommendation.
    """

    has_insecure_http = not data.is_https

    danger_signals = [
        signal
        for signal in signals
        if signal.outcome == SignalOutcome.DANGER
    ]

    # Security concerns take priority over evidence sufficiency.
    if has_insecure_http or danger_signals:

        reasons = [
            signal.explanation
            for signal in danger_signals
        ]

        if has_insecure_http and not any(
            "HTTP" in reason.upper()
            for reason in reasons
        ):
            reasons.append(
                "The page uses unencrypted HTTP transport."
            )

        return DecisionRecommendation(
            verdict=PurchaseRecommendation.AVOID,
            headline="AVOID — Material Security Risk Detected",
            explanation=(
                "The assessment detected a material technical "
                "security concern. Do not submit sensitive information "
                "or payment details through this page."
            ),
            supporting_reasons=reasons,
            unresolved_concerns=[
                "Merchant legitimacy has not been independently verified.",
                "Do not enter passwords, payment information or sensitive data.",
            ],
        )

    if not has_sufficient_evidence or risk_score is None:

        return DecisionRecommendation(
            verdict=PurchaseRecommendation.INSUFFICIENT_INFORMATION,
            headline=(
                "Insufficient Information to Support a Purchase Decision"
            ),
            explanation=(
                "The page does not expose enough product information "
                "to formulate a responsible recommendation. "
                "Merchant legitimacy is also not independently verified."
            ),
            supporting_reasons=[
                "Public product metadata extraction was incomplete."
            ],
            unresolved_concerns=[
                "Verify product details and final pricing.",
                "Verify the merchant's legal identity.",
                "Check independent customer feedback and return terms.",
            ],
        )

    has_price = is_available(data.price)
    has_seller = is_available(data.seller)

    has_reviews = (
        is_available(data.review_count)
        or is_available(data.rating)
    )

    has_product_schema = data.has_product_structured_data

    # These are listing observations, NOT verified trust signals.
    concerns = [
        "Merchant legitimacy has not been independently verified.",
        "Product authenticity has not been independently verified.",
        "Seller authorization and order-fulfilment reliability remain unknown.",
    ]

    if not has_price:
        concerns.append(
            "Price or currency is missing or ambiguous."
        )

    if not has_seller:
        concerns.append(
            "The actual seller or merchant has not been identified."
        )

    if not has_reviews:
        concerns.append(
            "Customer rating or review count is unavailable."
        )

    if not is_available(data.brand):
        concerns.append(
            "Brand identity was not extracted."
        )

    if not is_available(data.warranty):
        concerns.append(
            "Warranty terms were not extracted."
        )

    if not is_available(data.return_policy):
        concerns.append(
            "Return or refund terms were not extracted."
        )

    has_deceptive_domain = any(
        signal.signal_id == "DOM-01"
        and signal.outcome == SignalOutcome.WARNING
        for signal in signals
    )

    if has_deceptive_domain:
        concerns.append(
            "The hostname has unusual structural characteristics. "
            "Verify the registered domain independently."
        )

    supporting = []

    if data.is_https:
        supporting.append(
            "The connection uses HTTPS encryption. "
            "This does not verify merchant legitimacy."
        )

    if has_price:
        supporting.append(
            f"Listing price extracted: {data.price.value}."
        )

    if has_seller:
        supporting.append(
            f"Seller name declared on the page: {data.seller.value}."
        )

    if has_product_schema:
        supporting.append(
            "Product structured data was detected in the page markup."
        )

    if has_reviews:
        supporting.append(
            "Customer feedback metadata was detected on the page."
        )

    return DecisionRecommendation(
        verdict=PurchaseRecommendation.BUY_WITH_CAUTION,
        headline=(
            "BUY WITH CAUTION — Independent Verification Required"
        ),
        explanation=(
            "The listing contains usable information, but ShopShield "
            "does not currently have independent merchant verification. "
            "This recommendation is not an endorsement of the seller. "
            "Verify the merchant, product authenticity, payment protection "
            "and return terms before purchasing."
        ),
        supporting_reasons=supporting,
        unresolved_concerns=concerns,
    )


# ============================================================
# 8. EVIDENCE EXPLORER
# ============================================================

def build_evidence_explorer(
    data: ExtractedProductData,
    signals: List[RiskSignal],
    domain: str,
) -> List[EvidenceFinding]:

    findings: List[EvidenceFinding] = []

    # --------------------------------------------------------
    # TRANSPORT SECURITY
    # --------------------------------------------------------

    if data.is_https:

        findings.append(
            EvidenceFinding(
                id="EV-SEC-01",
                finding="Transport Layer Encryption (HTTPS)",
                category="Security & Privacy",
                outcome=SignalOutcome.PASS,
                supporting_evidence=(
                    "Connection uses HTTPS transport."
                ),
                source="Direct URL Protocol Verification",
                why_it_matters=(
                    "HTTPS encrypts data transmitted between "
                    "the browser and website."
                ),
                confidence_status="HIGH_CONFIDENCE",
                unresolved_limitations=(
                    "HTTPS does not independently verify "
                    "merchant legitimacy or product authenticity."
                ),
            )
        )

    else:

        findings.append(
            EvidenceFinding(
                id="EV-SEC-01",
                finding="Insecure Transport (HTTP)",
                category="Security & Privacy",
                outcome=SignalOutcome.DANGER,
                supporting_evidence=(
                    "Page uses unencrypted HTTP communication."
                ),
                source="Direct URL Protocol Verification",
                why_it_matters=(
                    "Unencrypted communication can expose "
                    "information transmitted over the connection."
                ),
                confidence_status="HIGH_CONFIDENCE",
                unresolved_limitations=(
                    "This protocol finding does not establish "
                    "whether the website is intentionally malicious."
                ),
            )
        )

    # --------------------------------------------------------
    # PRODUCT STRUCTURED DATA
    # --------------------------------------------------------

    if data.has_product_structured_data:

        findings.append(
            EvidenceFinding(
                id="EV-CAT-01",
                finding="Product Structured Data Detected",
                category="Data Transparency",
                outcome=SignalOutcome.PASS,
                supporting_evidence=(
                    "Schema.org Product JSON-LD markup detected. "
                    f"Types: {', '.join(data.raw_ld_types) or 'Product'}."
                ),
                source="JSON-LD Script Parser",
                why_it_matters=(
                    "Product structured data can make catalog "
                    "attributes easier to interpret consistently."
                ),
                confidence_status="HIGH_CONFIDENCE",
                unresolved_limitations=(
                    "Structured data is published by the website "
                    "and is not independent verification."
                ),
            )
        )

    else:

        findings.append(
            EvidenceFinding(
                id="EV-CAT-01",
                finding="Product Structured Data Not Detected",
                category="Data Transparency",
                outcome=SignalOutcome.INFO,
                supporting_evidence=(
                    "No Schema.org Product JSON-LD block was detected."
                ),
                source="JSON-LD Script Parser",
                why_it_matters=(
                    "Without product structured data, extraction "
                    "may rely on generic HTML heuristics."
                ),
                confidence_status="MODERATE_CONFIDENCE",
                unresolved_limitations=(
                    "Many legitimate websites do not publish "
                    "Product JSON-LD markup."
                ),
            )
        )

    # --------------------------------------------------------
    # PRICING TRANSPARENCY
    # --------------------------------------------------------

    if is_available(data.price):

        currency_text = (
            f" {data.currency.value}"
            if is_available(data.currency)
            else ""
        )

        findings.append(
            EvidenceFinding(
                id="EV-PRC-01",
                finding="Explicit Price Declaration",
                category="Pricing & Value",
                outcome=SignalOutcome.PASS,
                supporting_evidence=(
                    f"Extracted price: {data.price.value}"
                    f"{currency_text}."
                ),
                source=data.price.source_method,
                why_it_matters=(
                    "A clearly stated price helps buyers "
                    "understand the advertised purchase cost."
                ),
                confidence_status="HIGH_CONFIDENCE",
                unresolved_limitations=(
                    "Shipping fees, taxes and checkout changes "
                    "may affect the final amount."
                ),
            )
        )

    else:

        findings.append(
            EvidenceFinding(
                id="EV-PRC-01",
                finding="Price Not Extracted",
                category="Pricing & Value",
                outcome=SignalOutcome.INFO,
                supporting_evidence=(
                    "No explicit price was extracted from "
                    "the available public page data."
                ),
                source="HTML Price Extractor",
                why_it_matters=(
                    "Without a reliable price, purchase cost "
                    "cannot be assessed."
                ),
                confidence_status="INSUFFICIENT_EVIDENCE",
                unresolved_limitations=(
                    "Client-side rendering or restricted public "
                    "markup may prevent automated extraction."
                ),
            )
        )

    # --------------------------------------------------------
    # SELLER IDENTITY
    # --------------------------------------------------------

    has_seller = is_available(data.seller)
    has_brand = is_available(data.brand)

    if has_seller:

        findings.append(
            EvidenceFinding(
                id="EV-ID-01",
                finding="Seller Identity Declared",
                category="Identity & Verification",
                outcome=SignalOutcome.PASS,
                supporting_evidence=(
                    f"Declared seller: '{data.seller.value}'."
                ),
                source=data.seller.source_method,
                why_it_matters=(
                    "A declared seller gives buyers an entity "
                    "to investigate before purchasing."
                ),
                confidence_status="HIGH_CONFIDENCE",
                unresolved_limitations=(
                    "A declared seller name is not proof of "
                    "legal registration or seller authorization."
                ),
            )
        )

    elif has_brand:

        findings.append(
            EvidenceFinding(
                id="EV-ID-01",
                finding="Brand Identified; Seller Unknown",
                category="Identity & Verification",
                outcome=SignalOutcome.INFO,
                supporting_evidence=(
                    f"Declared brand: '{data.brand.value}'. "
                    "The actual seller was not identified."
                ),
                source=data.brand.source_method,
                why_it_matters=(
                    "Brand identity helps identify the product, "
                    "but does not identify the merchant selling it."
                ),
                confidence_status="HIGH_CONFIDENCE",
                unresolved_limitations=(
                    "The seller and its authorization status "
                    "remain unverified."
                ),
            )
        )

    else:

        findings.append(
            EvidenceFinding(
                id="EV-ID-01",
                finding="Seller and Brand Not Identified",
                category="Identity & Verification",
                outcome=SignalOutcome.INFO,
                supporting_evidence=(
                    "Neither seller nor brand was extracted "
                    "from the available page data."
                ),
                source="Identity Extraction Heuristics",
                why_it_matters=(
                    "Merchant identity is important when "
                    "investigating accountability and buyer recourse."
                ),
                confidence_status="INSUFFICIENT_EVIDENCE",
                unresolved_limitations=(
                    "Names may appear in page elements that "
                    "the extractor cannot access."
                ),
            )
        )

    # --------------------------------------------------------
    # CUSTOMER FEEDBACK
    # --------------------------------------------------------

    has_reviews = (
        is_available(data.review_count)
        or is_available(data.rating)
    )

    if has_reviews:

        rating_text = (
            data.rating.value
            if is_available(data.rating)
            else "Not available"
        )

        count_text = (
            data.review_count.value
            if is_available(data.review_count)
            else "Not available"
        )

        findings.append(
            EvidenceFinding(
                id="EV-SOC-01",
                finding="Customer Feedback Metadata Detected",
                category="Customer Feedback",
                outcome=SignalOutcome.PASS,
                supporting_evidence=(
                    f"Reported rating: {rating_text}; "
                    f"reported review count: {count_text}."
                ),
                source="Review Extraction Metadata",
                why_it_matters=(
                    "Published customer feedback can help buyers "
                    "understand reported product experiences."
                ),
                confidence_status="HIGH_CONFIDENCE",
                unresolved_limitations=(
                    "Published ratings and review counts "
                    "are not independently authenticated."
                ),
            )
        )

    else:

        findings.append(
            EvidenceFinding(
                id="EV-SOC-01",
                finding="Customer Feedback Not Extracted",
                category="Customer Feedback",
                outcome=SignalOutcome.INFO,
                supporting_evidence=(
                    "No customer rating or review count "
                    "was extracted from the available markup."
                ),
                source="Review Extractor",
                why_it_matters=(
                    "Customer satisfaction cannot be evaluated "
                    "without published feedback information."
                ),
                confidence_status="INSUFFICIENT_EVIDENCE",
                unresolved_limitations=(
                    "Absence of extracted reviews does not mean "
                    "that the product has no reviews or is fraudulent."
                ),
            )
        )

    return findings


# ============================================================
# 9. MAIN RISK ASSESSMENT ENGINE
# ============================================================

def assess_risk(
    data: ExtractedProductData,
    submitted_url: str,
    additional_signals: Optional[List[RiskSignal]] = None,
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
    List[EvidenceFinding],
]:

    signals: List[RiskSignal] = []
    precautions: List[Precaution] = []

    methodology_notes = [
        "Rule-based deterministic adverse-indicator model.",
        "Risk score starts at 0 observed adverse points.",
        "Positive listing attributes do not reduce the risk score.",
        "HTTPS indicates encrypted transport, not merchant legitimacy.",
        "Seller names, ratings and structured data are website-published claims.",
        "Missing metadata is treated as uncertainty, not proof of fraud.",
        "The score measures detected indicators, not overall merchant safety.",
        "0 means no adverse indicators were detected by the current checks; it does not mean safe.",
        "Current categories: 0-30 LOW_RISK, 31-60 MEDIUM_RISK, 61-100 HIGH_RISK.",
        "Numerical merchant trust scores are not generated.",
        "BUY recommendations are disabled until independent merchant verification is integrated.",
    ]

    parsed_url = urlparse(submitted_url)
    domain = (parsed_url.hostname or "").lower()

    # ========================================================
    # SIGNAL 1: HTTPS
    # ========================================================

    if data.is_https:

        signals.append(
            RiskSignal(
                signal_id="SEC-01",
                signal_name="Encrypted Transport (HTTPS)",
                category="TECHNICAL_SECURITY",
                outcome=SignalOutcome.PASS,
                score_impact=0,
                evidence="URL protocol is HTTPS.",
                explanation=(
                    "The page uses TLS transport encryption."
                ),
                data_source="URL Scheme Validation",
                limitations=(
                    "HTTPS does not establish merchant legitimacy."
                ),
            )
        )

    else:

        signals.append(
            RiskSignal(
                signal_id="SEC-01",
                signal_name="Insecure Transport (HTTP)",
                category="TECHNICAL_SECURITY",
                outcome=SignalOutcome.DANGER,
                score_impact=35,
                evidence="URL protocol is unencrypted HTTP.",
                explanation=(
                    "The page does not provide encrypted transport. "
                    "Sensitive information may be exposed in transit."
                ),
                data_source="URL Scheme Validation",
                limitations=(
                    "This finding concerns transport security "
                    "and does not independently prove fraud."
                ),
            )
        )

        precautions.append(
            Precaution(
                level="CRITICAL",
                title="Do Not Enter Sensitive Data",
                description=(
                    "This page uses unencrypted HTTP. "
                    "Do not enter passwords, payment details "
                    "or sensitive personal information."
                ),
            )
        )

    # ========================================================
    # SIGNAL 2: DOMAIN STRUCTURE
    # ========================================================

    subdomain_parts = domain.split(".") if domain else []

    has_excessive_subdomains = len(subdomain_parts) > 4
    has_hyphen_spam = domain.count("-") >= 3

    if has_excessive_subdomains or has_hyphen_spam:

        signals.append(
            RiskSignal(
                signal_id="DOM-01",
                signal_name="Unusual Domain Structure",
                category="TECHNICAL_SECURITY",
                outcome=SignalOutcome.WARNING,
                score_impact=10,
                evidence=(
                    f"Hostname '{domain}' contains "
                    f"{len(subdomain_parts)} hostname levels "
                    f"and {domain.count('-')} hyphens."
                ),
                explanation=(
                    "The hostname has unusual structural "
                    "characteristics that warrant independent verification."
                ),
                data_source="Hostname Structural Heuristics",
                limitations=(
                    "Some legitimate platforms use complex hostnames. "
                    "This heuristic is not proof of phishing."
                ),
            )
        )

        precautions.append(
            Precaution(
                level="WARNING",
                title="Verify Domain Authenticity",
                description=(
                    "Check the registered domain carefully "
                    "and confirm that it belongs to the intended business."
                ),
            )
        )

    else:

        signals.append(
            RiskSignal(
                signal_id="DOM-01",
                signal_name="Conventional Domain Structure",
                category="TECHNICAL_SECURITY",
                outcome=SignalOutcome.PASS,
                score_impact=0,
                evidence=(
                    f"Hostname '{domain}' has no detected "
                    "excessive subdomain or hyphen pattern."
                ),
                explanation=(
                    "No unusual hostname structure was detected "
                    "by the current heuristic."
                ),
                data_source="Hostname Structural Heuristics",
                limitations=(
                    "A conventional hostname does not prove "
                    "business legitimacy."
                ),
            )
        )

    # ========================================================
    # SIGNAL 3: PRODUCT STRUCTURED DATA
    # ========================================================

    if data.has_product_structured_data:

        types_str = (
            ", ".join(data.raw_ld_types)
            if data.raw_ld_types
            else "Product"
        )

        signals.append(
            RiskSignal(
                signal_id="META-01",
                signal_name="Product Structured Data Detected",
                category="CONTENT_INTEGRITY",
                outcome=SignalOutcome.PASS,
                score_impact=0,
                evidence=(
                    f"Schema.org Product JSON-LD detected. "
                    f"Types: {types_str}."
                ),
                explanation=(
                    "The page publishes machine-readable "
                    "product catalog metadata."
                ),
                data_source="HTML JSON-LD Parser",
                limitations=(
                    "Structured metadata is site-published information "
                    "and does not independently verify the product."
                ),
            )
        )

    else:

        signals.append(
            RiskSignal(
                signal_id="META-01",
                signal_name="Product Structured Data Not Detected",
                category="CONTENT_INTEGRITY",
                outcome=SignalOutcome.INFO,
                score_impact=0,
                evidence=(
                    "No Schema.org Product JSON-LD block was detected."
                ),
                explanation=(
                    "Product structured data was not available "
                    "in the extracted public markup."
                ),
                data_source="HTML JSON-LD Parser",
                limitations=(
                    "Many legitimate websites do not publish "
                    "Product JSON-LD. Missing schema is not proof of fraud."
                ),
            )
        )

    # ========================================================
    # SIGNAL 4: PRICING
    # ========================================================

    if is_available(data.price):

        curr_text = (
            f" ({data.currency.value})"
            if is_available(data.currency)
            else ""
        )

        signals.append(
            RiskSignal(
                signal_id="PRC-01",
                signal_name="Price Extracted",
                category="PRICING_CLARITY",
                outcome=SignalOutcome.PASS,
                score_impact=0,
                evidence=(
                    f"Extracted price: {data.price.value}{curr_text}."
                ),
                explanation=(
                    "An explicit product price was extracted "
                    "from the public page data."
                ),
                data_source=data.price.source_method,
                limitations=(
                    "The final checkout amount may include "
                    "taxes, delivery charges or other fees."
                ),
            )
        )

    else:

        signals.append(
            RiskSignal(
                signal_id="PRC-01",
                signal_name="Price Not Extracted",
                category="PRICING_CLARITY",
                outcome=SignalOutcome.INFO,
                score_impact=0,
                evidence=(
                    "No reliable price was extracted "
                    "from the available page markup."
                ),
                explanation=(
                    "The listed price could not be read "
                    "from the extracted public data."
                ),
                data_source="Price Extraction Heuristics",
                limitations=(
                    "Dynamic JavaScript rendering or extraction "
                    "restrictions may prevent price retrieval."
                ),
            )
        )

        precautions.append(
            Precaution(
                level="ADVISORY",
                title="Verify the Final Purchase Price",
                description=(
                    "Check the product page and final checkout "
                    "screen for the actual price, taxes, delivery "
                    "fees and additional charges."
                ),
            )
        )

    # ========================================================
    # SIGNAL 5: SELLER AND BRAND IDENTITY
    # ========================================================

    has_seller = is_available(data.seller)
    has_brand = is_available(data.brand)

    if has_seller:

        signals.append(
            RiskSignal(
                signal_id="ID-01",
                signal_name="Seller Identity Declared",
                category="IDENTITY_TRANSPARENCY",
                outcome=SignalOutcome.PASS,
                score_impact=0,
                evidence=(
                    f"Declared seller: '{data.seller.value}'."
                ),
                explanation=(
                    "The page explicitly declares a seller identity."
                ),
                data_source=data.seller.source_method,
                limitations=(
                    "A declared seller name does not independently "
                    "prove legal registration or authorization."
                ),
            )
        )

    elif has_brand:

        signals.append(
            RiskSignal(
                signal_id="ID-01",
                signal_name="Brand Identified; Seller Unknown",
                category="IDENTITY_TRANSPARENCY",
                outcome=SignalOutcome.INFO,
                score_impact=0,
                evidence=(
                    f"Brand declared as '{data.brand.value}', "
                    "but the seller was not identified."
                ),
                data_source=data.brand.source_method,
                explanation=(
                    "Brand identity helps identify the product "
                    "but does not establish who is selling it."
                ),
                limitations=(
                    "The seller's legal identity and authorization "
                    "remain unverified."
                ),
            )
        )

    else:

        signals.append(
            RiskSignal(
                signal_id="ID-01",
                signal_name="Seller and Brand Not Identified",
                category="IDENTITY_TRANSPARENCY",
                outcome=SignalOutcome.INFO,
                score_impact=0,
                evidence=(
                    "Neither seller nor brand was extracted."
                ),
                explanation=(
                    "Merchant identity could not be established "
                    "from the available public page data."
                ),
                data_source="Identity Extraction Heuristics",
                limitations=(
                    "Some websites display identity information "
                    "only in inaccessible page elements."
                ),
            )
        )

        precautions.append(
            Precaution(
                level="ADVISORY",
                title="Verify Merchant Identity",
                description=(
                    "Look for the seller's legal business name, "
                    "contact details, address and return policy."
                ),
            )
        )

    # ========================================================
    # SIGNAL 6: CUSTOMER FEEDBACK
    # ========================================================

    has_reviews = is_available(data.review_count)
    has_rating = is_available(data.rating)

    if has_reviews or has_rating:

        review_count_text = (
            data.review_count.value
            if has_reviews
            else "Not specified"
        )

        rating_text = (
            data.rating.value
            if has_rating
            else "Not specified"
        )

        signals.append(
            RiskSignal(
                signal_id="SOC-01",
                signal_name="Customer Feedback Metadata Detected",
                category="SOCIAL_PROOF",
                outcome=SignalOutcome.PASS,
                score_impact=0,
                evidence=(
                    f"Reported rating: {rating_text}; "
                    f"reported review count: {review_count_text}."
                ),
                explanation=(
                    "The page publishes customer rating "
                    "or review-count information."
                ),
                data_source="Review Extraction Metadata",
                limitations=(
                    "Published customer feedback is not "
                    "independently authenticated."
                ),
            )
        )

    else:

        signals.append(
            RiskSignal(
                signal_id="SOC-01",
                signal_name="Customer Feedback Not Extracted",
                category="SOCIAL_PROOF",
                outcome=SignalOutcome.INFO,
                score_impact=0,
                evidence=(
                    "No rating or review count was extracted."
                ),
                explanation=(
                    "Customer feedback could not be assessed "
                    "from the available public markup."
                ),
                data_source="Review Extraction Metadata",
                limitations=(
                    "Absence of extracted reviews does not indicate fraud."
                ),
            )
        )

        precautions.append(
            Precaution(
                level="ADVISORY",
                title="Check Independent Customer Feedback",
                description=(
                    "Look for independent customer experiences "
                    "before purchasing from an unfamiliar seller."
                ),
            )
        )

    # ========================================================
    # GENERAL PURCHASE PRECAUTION
    # ========================================================

    precautions.append(
        Precaution(
            level="ADVISORY",
            title="Use Protected Payment Options",
            description=(
                "Use payment methods that provide buyer protection "
                "and avoid transferring money through unprotected channels."
            ),
        )
    )

    # ========================================================
    # FINAL EVIDENCE AND ASSESSMENTS
    # ========================================================

    is_sufficient, sufficiency_reason = (
        evaluate_evidence_sufficiency(data)
    )

    satisfaction_assessment = build_customer_satisfaction(data)

    value_assessment = build_value_for_money(data)

    quality_assessment = build_quality_assessment(data)

    seller_assessment = build_seller_assessment(
        data,
        domain,
    )

    evidence_explorer = build_evidence_explorer(
        data,
        signals,
        domain,
    )

    # ========================================================
    # RISK SCORE CALCULATION
    # ========================================================

    # Only adverse indicators contribute points.
    # Positive listing attributes do not reduce the score.

    # Add independently generated scam-detection signals.
    # Keep the existing deterministic scoring model.
    if additional_signals:
        existing_ids = {signal.signal_id for signal in signals}
        signals.extend(
            signal for signal in additional_signals
            if signal.signal_id not in existing_ids
        )

    final_score = sum(
        max(0, signal.score_impact)
        for signal in signals
    )

    final_score = max(0, min(100, final_score))

    # ========================================================
    # INSUFFICIENT EVIDENCE
    # ========================================================

    if not is_sufficient:

        trust_assessment = build_trust_assessment(
            False,
            None,
            signals,
            data,
        )

        recommendation = build_purchase_recommendation(
            False,
            None,
            signals,
            data,
        )

        return (
            False,
            None,
            RiskCategory.INSUFFICIENT_EVIDENCE,
            (
                "Insufficient data for a reliable product assessment. "
                f"{sufficiency_reason}"
            ),
            signals,
            precautions,
            methodology_notes,
            recommendation,
            trust_assessment,
            satisfaction_assessment,
            value_assessment,
            quality_assessment,
            seller_assessment,
            evidence_explorer,
        )

    # ========================================================
    # RISK CATEGORY
    # ========================================================

    if final_score <= 30:

        category = RiskCategory.LOW_RISK

        summary = (
            f"Observed Risk Indicators: {final_score}/100. "
            "The current checks detected relatively few adverse "
            "indicators. This does not establish that the merchant "
            "or product is safe or trustworthy."
        )

    elif final_score <= 60:

        category = RiskCategory.MEDIUM_RISK

        summary = (
            f"Observed Risk Indicators: {final_score}/100. "
            "One or more adverse technical or domain indicators "
            "were detected. Investigate the findings before purchasing."
        )

    else:

        category = RiskCategory.HIGH_RISK

        summary = (
            f"Observed Risk Indicators: {final_score}/100. "
            "The current checks detected significant adverse indicators. "
            "Avoid proceeding until the issues are resolved."
        )

    # ========================================================
    # FINAL TRUST AND PURCHASE RECOMMENDATION
    # ========================================================

    trust_assessment = build_trust_assessment(
        True,
        final_score,
        signals,
        data,
    )

    recommendation = build_purchase_recommendation(
        True,
        final_score,
        signals,
        data,
    )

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
        evidence_explorer,
    )