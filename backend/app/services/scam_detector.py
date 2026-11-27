"""
scam_detector.py
=================
Shopping-specific scam and fraud pattern detection for ShopShield AI.

Checks:
- Fake shopping website indicators.
- Suspicious pricing and discount patterns.
- Payment scam indicators.
- Seller fraud signals.
- Urgency and pressure patterns.

All results are heuristic. Missing data is uncertainty, NOT proof of fraud.
"""

import re
from typing import List, Tuple, Optional

from backend.app.models.schemas import (
    ExtractedProductData,
    ExtractionStatus,
    RiskSignal,
    SignalOutcome,
)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _is_available(field) -> bool:
    return (
        field is not None
        and field.status == ExtractionStatus.AVAILABLE
        and bool(field.value)
    )


def _signal(
    signal_id: str,
    signal_name: str,
    category: str,
    outcome: SignalOutcome,
    score_impact: int,
    evidence: str,
    explanation: str,
    data_source: str = "Page content analysis",
    limitations: str = "",
) -> RiskSignal:
    return RiskSignal(
        signal_id=signal_id,
        signal_name=signal_name,
        category=category,
        outcome=outcome,
        score_impact=score_impact,
        evidence=evidence,
        explanation=explanation,
        data_source=data_source,
        limitations=limitations or (
            "This check is heuristic. The absence of information is uncertainty, "
            "not proof of fraud."
        ),
    )


# ---------------------------------------------------------------------------
# 1. PRICE AND DISCOUNT ANALYSIS
# ---------------------------------------------------------------------------

# Prices below these thresholds for well-known product types trigger a check.
# These are approximate "too cheap" thresholds in INR.
SUSPICIOUSLY_CHEAP_PATTERNS = [
    # (product keywords, min_suspicious_price_INR)
    (["iphone", "apple iphone"], 5000),
    (["samsung galaxy", "galaxy s", "galaxy a"], 2000),
    (["macbook", "macbook pro", "macbook air"], 10000),
    (["ps5", "playstation 5"], 5000),
    (["xbox"], 5000),
    (["dyson"], 2000),
]

EXTREME_DISCOUNT_THRESHOLD = 85  # Discounts above 85% are extremely suspicious


def analyze_price_risk(
    data: ExtractedProductData,
    page_text: str = "",
) -> List[RiskSignal]:
    """
    Detect suspicious pricing patterns in extracted product data.
    """
    signals: List[RiskSignal] = []

    # --- Extreme discount percentage detection ---
    # Look for explicit discount percentages in page text
    discount_matches = re.findall(
        r"(\d{1,3})\s*%\s*(?:off|discount|sale|savings?)",
        page_text,
        re.IGNORECASE,
    )

    if discount_matches:
        max_discount = max(int(d) for d in discount_matches if d.isdigit())

        if max_discount >= EXTREME_DISCOUNT_THRESHOLD:
            signals.append(_signal(
                signal_id="PRICE-01",
                signal_name="Extreme Discount Detected",
                category="Pricing Anomaly",
                outcome=SignalOutcome.WARNING,
                score_impact=20,
                evidence=f"Detected discount: {max_discount}% off.",
                explanation=(
                    f"A discount of {max_discount}% is unusually high. "
                    "While genuine clearance sales exist, extreme discounts "
                    "are a common tactic used by fake shopping sites to lure buyers."
                ),
                limitations=(
                    "Some genuine clearance sales offer very high discounts. "
                    "This is a risk indicator, not proof of fraud."
                ),
            ))

        elif max_discount >= 70:
            signals.append(_signal(
                signal_id="PRICE-01",
                signal_name="High Discount Detected",
                category="Pricing Anomaly",
                outcome=SignalOutcome.INFO,
                score_impact=5,
                evidence=f"Detected discount: {max_discount}% off.",
                explanation=(
                    f"A discount of {max_discount}% was detected on the page. "
                    "Verify the original price independently before purchase."
                ),
                limitations="High discounts can be legitimate during sales events.",
            ))

    # --- Price extraction available, check for suspiciously low price ---
    if _is_available(data.price) and _is_available(data.title):
        title_lower = str(data.title.value).lower()

        try:
            price_str = re.sub(r"[^\d.]", "", str(data.price.value))
            price_val = float(price_str) if price_str else None
        except (ValueError, TypeError):
            price_val = None

        if price_val is not None:
            # Currency-aware check
            currency = ""
            if _is_available(data.currency):
                currency = str(data.currency.value).upper()

            # For INR prices only
            if currency in ("INR", "₹") or not currency:
                for keywords, min_price in SUSPICIOUSLY_CHEAP_PATTERNS:
                    if any(kw in title_lower for kw in keywords):
                        if price_val < min_price:
                            signals.append(_signal(
                                signal_id="PRICE-02",
                                signal_name="Suspiciously Low Price",
                                category="Pricing Anomaly",
                                outcome=SignalOutcome.WARNING,
                                score_impact=25,
                                evidence=(
                                    f"Listed price {currency} {price_val:.0f} "
                                    f"appears extremely low for '{keywords[0]}'."
                                ),
                                explanation=(
                                    "The listed price for this product category is far below "
                                    "typical market prices. Counterfeit goods, non-delivery "
                                    "scams, and bait-and-switch tactics often feature prices "
                                    "that are too good to be true."
                                ),
                                limitations=(
                                    "Price ranges vary by region, condition (new/used/refurbished), "
                                    "and market. This check uses approximate category thresholds."
                                ),
                            ))
                        break

    return signals


# ---------------------------------------------------------------------------
# 2. FAKE SHOPPING WEBSITE INDICATORS
# ---------------------------------------------------------------------------

FAKE_SITE_URGENT_PHRASES = [
    r"limited\s+stock",
    r"only\s+\d+\s+left",
    r"hurry[\s,!]",
    r"offer\s+expires",
    r"ends\s+in\s+\d+",
    r"flash\s+sale",
    r"limited\s+time",
    r"act\s+now",
    r"don.t\s+miss",
    r"grab\s+it\s+now",
    r"buy\s+now\s+before",
]

SUSPICIOUS_PAYMENT_PHRASES = [
    r"pay\s+(directly|via|through)\s+(whatsapp|telegram|instagram|facebook)",
    r"send\s+money\s+(to|via)\s+(upi|paytm|phonepe|gpay|google\s*pay)",
    r"transfer\s+to\s+(our\s+)?(personal\s+)?account",
    r"pay\s+advance",
    r"cod\s+not\s+available",
    r"only\s+upi\s+(payment|accepted)",
    r"deposit\s+(first|before)",
    r"send\s+otp",
    r"share\s+(your\s+)?(otp|pin|password)",
    r"install\s+anydesk",
    r"install\s+teamviewer",
    r"remote\s+access",
    r"click\s+here\s+to\s+pay",
    r"outside\s+(the\s+)?platform",
    r"off\s+platform\s+payment",
    r"personal\s+bank\s+transfer",
]

FAKE_SITE_CLAIM_PATTERNS = [
    r"100\s*%\s*genuine",
    r"100\s*%\s*original",
    r"certified\s+authentic",
    r"direct\s+from\s+factory",
    r"factory\s+price",
    r"wholesale\s+price",
    r"we\s+are\s+authorized",
    r"official\s+distributor",
    r"verified\s+seller",
]


def analyze_fake_site_indicators(
    page_text: str,
    url: str = "",
) -> List[RiskSignal]:
    """
    Detect patterns in page content associated with fake shopping sites.
    """
    signals: List[RiskSignal] = []
    page_lower = page_text.lower()

    # --- Payment scam phrases ---
    payment_matches = []
    for pattern in SUSPICIOUS_PAYMENT_PHRASES:
        if re.search(pattern, page_lower, re.IGNORECASE):
            payment_matches.append(pattern.split(r"\s+")[0].replace("\\", ""))

    if payment_matches:
        signals.append(_signal(
            signal_id="SCAM-01",
            signal_name="Suspicious Payment Instructions",
            category="Payment Scam",
            outcome=SignalOutcome.DANGER,
            score_impact=35,
            evidence=(
                f"Suspicious payment-related language detected: "
                + ", ".join(payment_matches[:3])
            ),
            explanation=(
                "The page contains language typically associated with payment scams: "
                "requests to pay via UPI directly to individuals, Telegram/WhatsApp "
                "payments, or instructions to share OTPs. "
                "Legitimate platforms never request payment outside their checkout system."
            ),
            limitations=(
                "These patterns may appear in legitimate pages under certain contexts. "
                "Review the page manually before making a judgment."
            ),
        ))

    # --- Extreme urgency pressure ---
    urgency_matches = []
    for pattern in FAKE_SITE_URGENT_PHRASES:
        if re.search(pattern, page_lower, re.IGNORECASE):
            urgency_matches.append(pattern.split(r"\s+")[0].replace("\\", ""))

    if len(urgency_matches) >= 3:
        signals.append(_signal(
            signal_id="SCAM-02",
            signal_name="High-Pressure Urgency Tactics",
            category="Fake Site Pattern",
            outcome=SignalOutcome.WARNING,
            score_impact=15,
            evidence=(
                f"Multiple urgency phrases detected ({len(urgency_matches)} matched)."
            ),
            explanation=(
                "The page uses multiple high-pressure urgency tactics. "
                "While common in legitimate sales, excessive urgency language "
                "is a hallmark of fraudulent shopping sites that push buyers to "
                "make decisions without proper verification."
            ),
            limitations="Urgency phrases are very common in legitimate e-commerce.",
        ))

    return signals


# ---------------------------------------------------------------------------
# 3. SELLER FRAUD SIGNALS
# ---------------------------------------------------------------------------

def analyze_seller_risk(
    data: ExtractedProductData,
) -> List[RiskSignal]:
    """
    Assess seller-related risk signals from extracted data.
    """
    signals: List[RiskSignal] = []

    # --- Seller identity check ---
    if not _is_available(data.seller):
        signals.append(_signal(
            signal_id="SELLER-01",
            signal_name="Seller Identity Undisclosed",
            category="Seller Assessment",
            outcome=SignalOutcome.INFO,
            score_impact=0,
            evidence="No seller name was declared in page metadata.",
            explanation=(
                "The seller's identity was not found in structured page markup. "
                "On legitimate marketplaces, sellers are usually identified in "
                "their Schema.org data or product listing. "
                "An absent seller field is uncertainty, not proof of fraud."
            ),
            limitations=(
                "Many legitimate stores omit seller information from structured data. "
                "This is not an indicator of fraud by itself."
            ),
        ))

    # --- Rating with zero reviews (suspicious pattern) ---
    if _is_available(data.rating) and _is_available(data.review_count):
        try:
            review_count = int(str(data.review_count.value).replace(",", ""))
            rating_val = float(str(data.rating.value))

            if review_count < 5 and rating_val >= 4.8:
                signals.append(_signal(
                    signal_id="SELLER-02",
                    signal_name="Suspiciously High Rating with Minimal Reviews",
                    category="Seller Assessment",
                    outcome=SignalOutcome.WARNING,
                    score_impact=15,
                    evidence=(
                        f"Rating: {rating_val} from only {review_count} reviews."
                    ),
                    explanation=(
                        "A very high rating based on very few reviews may indicate "
                        "fake or seeded reviews. Genuine product ratings generally "
                        "require a larger sample to be reliable."
                    ),
                    limitations=(
                        "New legitimate products can have few but genuine reviews. "
                        "This is a risk indicator, not conclusive proof."
                    ),
                ))
        except (ValueError, TypeError, AttributeError):
            pass

    return signals


# ---------------------------------------------------------------------------
# 4. COMBINED SCAM DETECTION ENTRY POINT
# ---------------------------------------------------------------------------

def run_scam_detection(
    data: ExtractedProductData,
    page_text: str,
    url: str = "",
) -> Tuple[List[RiskSignal], int]:
    """
    Run all scam detection checks and return consolidated signals.

    Returns
    -------
    (signals, total_scam_score_addition)
    """
    all_signals: List[RiskSignal] = []

    all_signals.extend(analyze_price_risk(data, page_text))
    all_signals.extend(analyze_fake_site_indicators(page_text, url))
    all_signals.extend(analyze_seller_risk(data))

    total_impact = sum(s.score_impact for s in all_signals)
    return all_signals, total_impact
