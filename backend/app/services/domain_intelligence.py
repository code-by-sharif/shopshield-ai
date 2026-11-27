"""
domain_intelligence.py
=======================
Domain and merchant intelligence for ShopShield AI.

Checks:
- Typosquatting and lookalike domain detection.
- Brand impersonation via subdomains.
- Punycode / IDN risk.
- Suspicious TLD detection.
- Merchant classification.
- Domain structure anomalies.

This module performs ONLY local, non-network analysis.
All results are heuristic — they do not conclusively prove fraud.
"""

from typing import List, Optional, Tuple
from urllib.parse import urlparse

from backend.app.models.schemas import LinkSecurityFinding, SignalOutcome
from backend.app.services.redirect_resolver import (
    detect_typosquatting,
    detect_brand_in_subdomain,
    identify_merchant,
    KNOWN_MERCHANTS,
)


# ---------------------------------------------------------------------------
# SUSPICIOUS TLDs
# ---------------------------------------------------------------------------

# TLDs frequently abused for phishing — not automatically malicious.
SUSPICIOUS_TLDS: set = {
    ".tk", ".ml", ".ga", ".cf", ".gq",   # Freenom
    ".xyz", ".top", ".club", ".work",
    ".click", ".link", ".download",
    ".stream", ".gdn", ".win",
    ".review", ".accountant", ".bid",
    ".trade", ".loan",
}

# TLDs commonly used by legitimate Indian and global shopping sites.
LEGITIMATE_SHOPPING_TLDS: set = {
    ".com", ".in", ".co.in", ".net", ".org",
    ".co.uk", ".de", ".jp", ".ca", ".au",
    ".io", ".co", ".store", ".shop",
}


# ---------------------------------------------------------------------------
# HELPER
# ---------------------------------------------------------------------------

def _finding(
    check_id: str,
    check_name: str,
    outcome: SignalOutcome,
    evidence: str,
    explanation: str,
    limitations: str = "",
) -> LinkSecurityFinding:

    return LinkSecurityFinding(
        check_id=check_id,
        check_name=check_name,
        outcome=outcome,
        evidence=evidence,
        explanation=explanation,
        data_source="Local domain analysis (heuristic)",
        limitations=limitations or (
            "This check is heuristic and cannot independently "
            "confirm whether a domain is malicious."
        ),
    )


# ---------------------------------------------------------------------------
# MAIN ANALYSIS FUNCTION
# ---------------------------------------------------------------------------

def analyze_domain_intelligence(
    url: str,
) -> Tuple[List[LinkSecurityFinding], bool]:
    """
    Perform local domain intelligence checks on a URL.

    Returns
    -------
    (findings, caution_detected)
        findings: list of LinkSecurityFinding results.
        caution_detected: True if any WARNING/DANGER finding was produced.
    """
    findings: List[LinkSecurityFinding] = []
    caution_detected = False

    try:
        parsed = urlparse(url)
        hostname = (parsed.hostname or "").lower().rstrip(".")
    except Exception:
        return findings, caution_detected

    if not hostname:
        return findings, caution_detected

    # Strip www
    bare_host = hostname
    if bare_host.startswith("www."):
        bare_host = bare_host[4:]

    parts = bare_host.split(".")
    tld = "." + ".".join(parts[-2:]) if len(parts) >= 2 else ""
    tld_single = "." + parts[-1] if parts else ""

    # ------------------------------------------------------------------
    # 1. Merchant identification
    # ------------------------------------------------------------------
    merchant_name, merchant_domain = identify_merchant(url)
    if merchant_name:
        findings.append(_finding(
            check_id="MERCHANT_IDENTIFIED",
            check_name="Merchant Identification",
            outcome=SignalOutcome.INFO,
            evidence=f"Recognised merchant: {merchant_name} ({merchant_domain})",
            explanation=(
                "The domain matched a known online shopping platform in the "
                "ShopShield merchant database."
            ),
            limitations=(
                "Merchant recognition is based on a static list of known domains. "
                "An unrecognised domain is not automatically suspicious."
            ),
        ))
    else:
        findings.append(_finding(
            check_id="MERCHANT_UNRECOGNISED",
            check_name="Merchant Identification",
            outcome=SignalOutcome.INFO,
            evidence=f"Domain not in ShopShield merchant database: {bare_host}",
            explanation=(
                "The domain was not matched to a known shopping platform. "
                "Many legitimate independent retailers and small businesses "
                "use custom domains."
            ),
            limitations=(
                "An unrecognised merchant domain is not evidence of fraud. "
                "The merchant database covers known platforms only."
            ),
        ))

    # ------------------------------------------------------------------
    # 2. Typosquatting detection
    # ------------------------------------------------------------------
    is_typo, matched_brand, edit_dist = detect_typosquatting(hostname)
    if is_typo and matched_brand:
        # Only warn if it is NOT an exact match to the legitimate domain
        actual_merchant, _ = identify_merchant(url)
        if actual_merchant is None:
            caution_detected = True
            findings.append(_finding(
                check_id="TYPOSQUATTING_SUSPECTED",
                check_name="Typosquatting Detection",
                outcome=SignalOutcome.WARNING,
                evidence=(
                    f"Domain '{bare_host}' closely resembles '{matched_brand}' "
                    f"(edit distance: {edit_dist})."
                ),
                explanation=(
                    f"The domain is visually similar to the well-known brand "
                    f"'{matched_brand}' but is not its verified domain. "
                    "Typosquatting domains impersonate popular brands to deceive users."
                ),
                limitations=(
                    "Edit-distance similarity does not prove impersonation intent. "
                    "Some similar domains are legitimate independent businesses."
                ),
            ))

    # ------------------------------------------------------------------
    # 3. Brand name in subdomain (impersonation)
    # ------------------------------------------------------------------
    is_brand_subdomain, brand_found = detect_brand_in_subdomain(hostname)
    if is_brand_subdomain and brand_found:
        actual_merchant, _ = identify_merchant(url)
        if actual_merchant is None:
            caution_detected = True
            findings.append(_finding(
                check_id="BRAND_IN_SUBDOMAIN",
                check_name="Brand Impersonation via Subdomain",
                outcome=SignalOutcome.WARNING,
                evidence=(
                    f"Brand name '{brand_found}' detected in subdomain of '{hostname}'."
                ),
                explanation=(
                    f"The domain appears to place a well-known brand name '{brand_found}' "
                    "in a subdomain to appear associated with that brand. "
                    "Phishing and scam sites often use this pattern."
                ),
                limitations=(
                    "Some legitimate services reference brand names in their subdomains. "
                    "This is an informational warning, not conclusive proof of fraud."
                ),
            ))

    # ------------------------------------------------------------------
    # 4. Suspicious TLD
    # ------------------------------------------------------------------
    is_suspicious_tld = (
        tld in SUSPICIOUS_TLDS
        or tld_single in SUSPICIOUS_TLDS
    )
    is_legitimate_tld = (
        tld in LEGITIMATE_SHOPPING_TLDS
        or tld_single in {".com", ".in", ".net", ".org", ".co", ".io", ".store", ".shop"}
    )

    if is_suspicious_tld:
        caution_detected = True
        findings.append(_finding(
            check_id="SUSPICIOUS_TLD",
            check_name="Top-Level Domain Assessment",
            outcome=SignalOutcome.WARNING,
            evidence=f"Domain uses TLD: {tld or tld_single}",
            explanation=(
                "This top-level domain is frequently associated with low-cost "
                "or free domain registrations, which are more commonly abused "
                "for phishing and fake shopping sites."
            ),
            limitations=(
                "Many legitimate websites use these TLDs. "
                "This is a risk indicator, not proof of fraud."
            ),
        ))
    elif is_legitimate_tld:
        findings.append(_finding(
            check_id="STANDARD_TLD",
            check_name="Top-Level Domain Assessment",
            outcome=SignalOutcome.INFO,
            evidence=f"Standard TLD detected: {tld or tld_single}",
            explanation=(
                "The domain uses a standard, widely-accepted top-level domain "
                "commonly used by legitimate online retailers."
            ),
            limitations="A legitimate TLD does not guarantee site trustworthiness.",
        ))

    # ------------------------------------------------------------------
    # 5. Punycode / IDN detection
    # ------------------------------------------------------------------
    if "xn--" in hostname:
        caution_detected = True
        try:
            decoded = hostname.encode("ascii").decode("idna")
        except Exception:
            decoded = hostname
        findings.append(_finding(
            check_id="PUNYCODE_IDN",
            check_name="Internationalized Domain Name",
            outcome=SignalOutcome.WARNING,
            evidence=f"Punycode domain detected: {hostname} (decoded: {decoded})",
            explanation=(
                "Internationalized domains can use visually similar characters "
                "from non-Latin alphabets to impersonate well-known brands. "
                "Carefully verify the actual domain before entering any information."
            ),
        ))

    # ------------------------------------------------------------------
    # 6. Excessive subdomain depth
    # ------------------------------------------------------------------
    if len(parts) >= 5:
        caution_detected = True
        findings.append(_finding(
            check_id="EXCESSIVE_SUBDOMAINS_DOMAIN_INTEL",
            check_name="Excessive Subdomain Depth",
            outcome=SignalOutcome.WARNING,
            evidence=f"Domain has {len(parts)} labels: {hostname}",
            explanation=(
                "An unusually deep subdomain structure makes it harder to identify "
                "the actual registered domain and can disguise the true owner."
            ),
            limitations="Some legitimate CDN and cloud services use deep subdomains.",
        ))

    # ------------------------------------------------------------------
    # 7. Numeric-heavy domain (suspicious pattern)
    # ------------------------------------------------------------------
    domain_name_part = parts[-2] if len(parts) >= 2 else parts[0]
    digit_ratio = sum(c.isdigit() for c in domain_name_part) / max(len(domain_name_part), 1)

    if digit_ratio > 0.5 and len(domain_name_part) > 4:
        caution_detected = True
        findings.append(_finding(
            check_id="NUMERIC_DOMAIN",
            check_name="Numeric Domain Pattern",
            outcome=SignalOutcome.WARNING,
            evidence=f"Domain name part '{domain_name_part}' is predominantly numeric.",
            explanation=(
                "Domain names that consist mostly of numbers are uncommon for "
                "legitimate retail businesses and can be associated with "
                "auto-generated or low-quality domains."
            ),
            limitations=(
                "Some legitimate platforms and CDNs use numeric domain components."
            ),
        ))

    # ------------------------------------------------------------------
    # 8. Suspicious shopping-related keywords in unrecognised domain
    # ------------------------------------------------------------------
    SCAM_BRAND_KEYWORDS = [
        "amazon", "flipkart", "myntra", "meesho", "nykaa", "ajio",
        "paytm", "phonepe", "croma", "reliance", "jiomart",
        "ebay", "walmart", "aliexpress", "temu", "shein",
    ]

    SCAM_DOMAIN_SUFFIXES = [
        "-sale", "-deal", "-discount", "-offer", "-cheap",
        "-online", "-store", "-shop", "-buy", "-india",
        "sale", "deal", "cheap", "discount",
    ]

    if actual_merchant is None:  # type: ignore[possibly-undefined]
        # Check if well-known brand appears in domain name
        for keyword in SCAM_BRAND_KEYWORDS:
            if keyword in bare_host:
                caution_detected = True
                findings.append(_finding(
                    check_id="BRAND_KEYWORD_IN_DOMAIN",
                    check_name="Brand Keyword in Unrecognised Domain",
                    outcome=SignalOutcome.WARNING,
                    evidence=f"Brand keyword '{keyword}' found in domain '{bare_host}'.",
                    explanation=(
                        f"The domain contains the name of a well-known shopping platform "
                        f"('{keyword}') but is not the verified domain of that platform. "
                        "Fake shopping sites commonly use brand names in their domain to "
                        "appear legitimate."
                    ),
                    limitations=(
                        "Some legitimate affiliate marketers and review sites "
                        "reference brand names in their domains."
                    ),
                ))
                break  # One finding per URL is sufficient

        # Check suspicious suffixes
        for suffix in SCAM_DOMAIN_SUFFIXES:
            if bare_host.startswith(suffix + ".") or f"-{suffix}." in bare_host or f"{suffix}-" in bare_host:
                caution_detected = True
                findings.append(_finding(
                    check_id="SUSPICIOUS_DOMAIN_PATTERN",
                    check_name="Suspicious Domain Suffix Pattern",
                    outcome=SignalOutcome.WARNING,
                    evidence=f"Suspicious pattern '{suffix}' found in domain '{bare_host}'.",
                    explanation=(
                        "Domain names containing promotional keywords like 'sale', "
                        "'deal', 'discount' or 'cheap' are commonly associated with "
                        "low-quality, temporary, or fraudulent shopping sites."
                    ),
                    limitations=(
                        "Many legitimate promotional sites use such keywords. "
                        "This is an informational pattern, not conclusive evidence of fraud."
                    ),
                ))
                break

    return findings, caution_detected
