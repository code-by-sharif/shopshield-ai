"""
link_security.py
=================
Universal link security analysis for ShopShield AI.

Performs independent, non-invasive URL security analysis before and after
page fetching. Integrates domain intelligence from domain_intelligence.py
and redirect analysis from redirect_resolver.py.

This module:
- Does NOT execute JavaScript.
- Does NOT download files.
- Does NOT bypass CAPTCHA or anti-bot protection.
- Does NOT make network requests (threat intel handled separately).

All analysis is local and heuristic.
"""

import ipaddress
from datetime import datetime, timezone
from typing import List, Optional
from urllib.parse import urlparse

from backend.app.models.schemas import (
    LinkSecurityAssessment,
    LinkSecurityFinding,
    ThreatIntelligenceResult,
    SignalOutcome,
)
from backend.app.services.domain_intelligence import analyze_domain_intelligence
from backend.app.services.redirect_resolver import (
    analyze_redirect_chain,
    is_shortener,
    is_tracking_link,
    extract_destination_from_params,
    SHORTENER_DOMAINS,
)


DISCLAIMER = (
    "This assessment uses URL structure and locally available signals. "
    "It does not guarantee that a website is safe or legitimate. "
    "HTTPS does not establish merchant trustworthiness. "
    "A website with no detected suspicious indicators may still be malicious."
)


# Common URL shortener domains (kept for backward compat + extended set).
URL_SHORTENERS = SHORTENER_DOMAINS


# Common suspicious words in URLs.
SUSPICIOUS_TERMS = {
    "verify-account",
    "confirm-password",
    "login-verify",
    "account-suspended",
    "secure-update",
    "password-reset",
    "banking-login",
    "wallet-connect",
    "claim-prize",
    "free-gift",
    "urgent-payment",
    "signin-verify",
    "kyc-update",
    "kyc-verify",
    "otp-verify",
    "reward-claim",
    "prize-winner",
    "lucky-winner",
}


# Shopping-specific suspicious URL patterns
SHOPPING_SCAM_URL_TERMS = {
    "free-iphone",
    "free-mobile",
    "win-prize",
    "lottery-winner",
    "congratulations-winner",
    "claim-offer",
    "exclusive-deal",
}


# ------------------------------------------------------------
# 1. AUTOMATIC URL CLASSIFICATION
# ------------------------------------------------------------

def classify_url_type(domain: str, path: str) -> str:
    """
    Classify URLs into broad service categories.

    Classification is based on known domains and URL paths.
    It does not determine whether a URL is safe.
    """

    domain = domain.lower().rstrip(".")
    path = path.lower()

    categories = {
        "TELEGRAM": [
            "t.me",
            "telegram.me",
            "telegram.org",
        ],

        "WHATSAPP": [
            "wa.me",
            "chat.whatsapp.com",
            "api.whatsapp.com",
        ],

        "SOCIAL_MEDIA": [
            "instagram.com",
            "facebook.com",
            "fb.com",
            "x.com",
            "twitter.com",
            "youtube.com",
            "youtu.be",
            "linkedin.com",
            "reddit.com",
            "pinterest.com",
            "snapchat.com",
            "threads.net",
            "koo.com",
            "sharechat.com",
            "moj.in",
        ],

        "E_COMMERCE_INDIA": [
            "amazon.in",
            "flipkart.com",
            "meesho.com",
            "myntra.com",
            "ajio.com",
            "nykaa.com",
            "tatacliq.com",
            "snapdeal.com",
            "jiomart.com",
            "croma.com",
            "reliancedigital.in",
            "vijaysales.com",
            "firstcry.com",
            "shopsy.in",
            "bigbasket.com",
            "blinkit.com",
            "zepto.com",
            "swiggy.in",
            "pepperfry.com",
            "paytmmall.com",
            "shopclues.com",
        ],

        "E_COMMERCE_INTERNATIONAL": [
            "amazon.com",
            "amazon.co.uk",
            "ebay.com",
            "ebay.in",
            "etsy.com",
            "walmart.com",
            "aliexpress.com",
            "alibaba.com",
            "temu.com",
            "shein.com",
            "bestbuy.com",
            "target.com",
            "newegg.com",
            "shopee.com",
            "lazada.com",
        ],

        "URL_SHORTENER": list(SHORTENER_DOMAINS),

        "PAYMENT": [
            "pay.google.com",
            "paypal.com",
            "razorpay.com",
            "paytm.com",
            "phonepe.com",
            "stripe.com",
            "cashfree.com",
            "instamojo.com",
            "ccavenue.com",
            "payu.in",
        ],

        "AFFILIATE": [
            "click.linksynergy.com",
            "go.skimresources.com",
            "prf.hn",
            "awin1.com",
            "shareasale.com",
            "clnk.in",
            "mrprt.in",
        ],
    }

    for category, domains in categories.items():
        if any(
            domain == item or domain.endswith("." + item)
            for item in domains
        ):
            return category

    # Authentication-related URLs.
    if any(term in path for term in [
        "login",
        "signin",
        "sign-in",
        "auth",
        "verify",
        "password",
        "account",
    ]):
        return "AUTHENTICATION"

    # File download-related URLs.
    if any(term in path for term in [
        "download",
        ".apk",
        ".exe",
        ".zip",
        ".pdf",
        ".dmg",
        ".msi",
    ]):
        return "FILE_DOWNLOAD"

    return "GENERAL_WEBSITE"


# ------------------------------------------------------------
# 2. FINDING BUILDER
# ------------------------------------------------------------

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
        data_source="Local URL analysis",
        limitations=limitations or (
            "This check is heuristic and cannot independently "
            "confirm whether a website is malicious."
        ),
    )


# ------------------------------------------------------------
# 3. DOMAIN NORMALIZATION
# ------------------------------------------------------------

def _get_domain(hostname: str) -> str:
    """
    Normalize a hostname for display and basic analysis.
    """

    hostname = hostname.rstrip(".").lower()

    try:
        return hostname.encode("idna").decode("ascii")
    except UnicodeError:
        return hostname


# ------------------------------------------------------------
# 4. UNIVERSAL LINK SECURITY ANALYSIS
# ------------------------------------------------------------

def analyze_link_security(
    submitted_url: str,
    validated_url: str,
    resolved_ips: list[str],
    redirect_chain: Optional[List[str]] = None,
    threat_intelligence: Optional[List[ThreatIntelligenceResult]] = None,
) -> LinkSecurityAssessment:
    """
    Performs independent, non-invasive URL security analysis.

    Extended checks (v1.1):
    - Automatic URL classification (expanded categories).
    - HTTPS encryption.
    - Domain identification.
    - Direct IP address usage.
    - Internationalized/Punycode domains.
    - Embedded URL credentials.
    - URL shorteners (expanded list).
    - Tracking and affiliate link detection.
    - Embedded destination parameter detection.
    - Suspicious URL patterns (expanded).
    - Shopping-specific scam URL patterns.
    - Excessive subdomains.
    - Unusual URL length.
    - DNS resolution.
    - Domain intelligence (typosquatting, impersonation, TLD).
    - Redirect chain analysis (mismatch detection).
    - Threat intelligence results (if provided).

    This function:
    - Does not execute JavaScript.
    - Does not download files.
    - Does not independently follow redirects.

    URL validation and SSRF protection must happen before calling it.
    """

    checked_at = datetime.now(timezone.utc).isoformat()

    parsed = urlparse(validated_url)

    hostname = parsed.hostname or ""
    domain = _get_domain(hostname)

    scheme = parsed.scheme.lower()

    findings = []

    caution_detected = False
    danger_detected = False

    # --------------------------------------------------------
    # 1. AUTOMATIC URL CLASSIFICATION
    # --------------------------------------------------------

    url_type = classify_url_type(domain, parsed.path)

    findings.append(
        _finding(
            check_id="URL_TYPE",
            check_name="Automatic URL Classification",
            outcome=SignalOutcome.INFO,
            evidence=f"Detected URL category: {url_type}",
            explanation=(
                "The URL category was identified using its "
                "domain name and path. Classification does "
                "not determine whether the URL is safe."
            ),
            limitations=(
                "Classification is heuristic and uses a list "
                "of recognized domains. Unknown services may "
                "be classified as GENERAL_WEBSITE."
            ),
        )
    )

    # --------------------------------------------------------
    # 2. HTTPS CHECK
    # --------------------------------------------------------

    if scheme == "https":

        findings.append(
            _finding(
                check_id="HTTPS_PRESENT",
                check_name="HTTPS Encryption",
                outcome=SignalOutcome.PASS,
                evidence="The submitted URL uses HTTPS.",
                explanation=(
                    "HTTPS encrypts communication between the browser "
                    "and the website. However, it does not prove that "
                    "the website or seller is trustworthy."
                ),
            )
        )

    else:

        caution_detected = True

        findings.append(
            _finding(
                check_id="HTTPS_MISSING",
                check_name="HTTPS Encryption",
                outcome=SignalOutcome.WARNING,
                evidence="The submitted URL uses HTTP instead of HTTPS.",
                explanation=(
                    "The connection does not use HTTPS encryption. "
                    "Sensitive information should not be submitted "
                    "through an unencrypted connection."
                ),
            )
        )

    # --------------------------------------------------------
    # 3. DOMAIN CHECK
    # --------------------------------------------------------

    if not hostname:

        caution_detected = True

        findings.append(
            _finding(
                check_id="INVALID_HOSTNAME",
                check_name="Hostname Verification",
                outcome=SignalOutcome.WARNING,
                evidence="No hostname could be identified.",
                explanation=(
                    "The URL does not contain a recognizable hostname."
                ),
            )
        )

    else:

        findings.append(
            _finding(
                check_id="DOMAIN_IDENTIFIED",
                check_name="Domain Identification",
                outcome=SignalOutcome.PASS,
                evidence=f"Identified hostname: {domain}",
                explanation=(
                    "The hostname was successfully extracted "
                    "from the submitted URL."
                ),
            )
        )

    # --------------------------------------------------------
    # 4. IP ADDRESS AS HOSTNAME
    # --------------------------------------------------------

    try:

        ipaddress.ip_address(hostname)

        caution_detected = True

        findings.append(
            _finding(
                check_id="IP_ADDRESS_HOST",
                check_name="Direct IP Address",
                outcome=SignalOutcome.WARNING,
                evidence=f"The URL uses an IP address: {hostname}",
                explanation=(
                    "The website is addressed directly through an IP "
                    "address instead of a conventional domain name. "
                    "This is not automatically malicious, but deserves "
                    "additional verification."
                ),
            )
        )

    except ValueError:

        pass

    # --------------------------------------------------------
    # 5. INTERNATIONALIZED DOMAIN / PUNYCODE
    # --------------------------------------------------------

    if "xn--" in domain:

        caution_detected = True

        findings.append(
            _finding(
                check_id="PUNYCODE_DOMAIN",
                check_name="Internationalized Domain",
                outcome=SignalOutcome.WARNING,
                evidence=f"Domain contains an IDN/Punycode label: {domain}",
                explanation=(
                    "Internationalized domains can contain visually "
                    "similar characters. Carefully verify the actual "
                    "domain before entering sensitive information."
                ),
            )
        )

    # --------------------------------------------------------
    # 6. URL CREDENTIALS CHECK
    # --------------------------------------------------------

    if parsed.username is not None or parsed.password is not None:

        caution_detected = True

        findings.append(
            _finding(
                check_id="URL_CREDENTIALS",
                check_name="Embedded URL Credentials",
                outcome=SignalOutcome.WARNING,
                evidence="The URL contains username or password components.",
                explanation=(
                    "Credentials embedded in URLs can be misleading "
                    "and may expose sensitive information. Verify the "
                    "actual destination before continuing."
                ),
            )
        )

    # --------------------------------------------------------
    # 7. URL SHORTENER CHECK
    # --------------------------------------------------------

    if is_shortener(submitted_url):

        caution_detected = True

        findings.append(
            _finding(
                check_id="URL_SHORTENER",
                check_name="URL Shortener Detection",
                outcome=SignalOutcome.WARNING,
                evidence=f"Recognized URL shortener: {domain}",
                explanation=(
                    "The destination is hidden behind a shortened URL. "
                    "Verify the final destination before trusting it."
                ),
                limitations=(
                    "Shortened URLs are commonly used for legitimate "
                    "sharing and marketing as well as malicious links. "
                    "This result does not establish malicious intent."
                ),
            )
        )

    # --------------------------------------------------------
    # 8. TRACKING / AFFILIATE LINK DETECTION
    # --------------------------------------------------------

    is_tracking, tracking_desc = is_tracking_link(submitted_url)
    if is_tracking and tracking_desc:
        findings.append(
            _finding(
                check_id="TRACKING_LINK",
                check_name="Affiliate / Tracking Link Detection",
                outcome=SignalOutcome.INFO,
                evidence=f"Recognized tracking service: {tracking_desc} ({domain})",
                explanation=(
                    "This URL passes through an affiliate or tracking service. "
                    "The final shopping destination may differ from the submitted domain. "
                    "Affiliate links are commonly used in legitimate price comparison "
                    "and cashback platforms."
                ),
                limitations=(
                    "Tracking links are legitimate in most affiliate marketing contexts. "
                    "Verify the final destination of the link."
                ),
            )
        )

    # --------------------------------------------------------
    # 9. EMBEDDED DESTINATION PARAMETER
    # --------------------------------------------------------

    embedded_dest = extract_destination_from_params(submitted_url)
    if embedded_dest:
        findings.append(
            _finding(
                check_id="EMBEDDED_DESTINATION",
                check_name="Embedded Destination URL",
                outcome=SignalOutcome.INFO,
                evidence=f"Destination parameter found in URL: {embedded_dest[:100]}",
                explanation=(
                    "The URL contains an embedded destination address in its parameters. "
                    "This is common in tracking, affiliate, and redirect links. "
                    "The actual shopping destination is the embedded address."
                ),
                limitations=(
                    "Embedded destinations are commonly used in legitimate affiliate marketing."
                ),
            )
        )

    # --------------------------------------------------------
    # 10. SUSPICIOUS URL PATTERNS
    # --------------------------------------------------------

    full_url_lower = validated_url.lower()

    matched_terms = [
        term
        for term in SUSPICIOUS_TERMS
        if term in full_url_lower
    ]

    if matched_terms:

        caution_detected = True

        findings.append(
            _finding(
                check_id="SUSPICIOUS_URL_TERMS",
                check_name="Suspicious URL Patterns",
                outcome=SignalOutcome.WARNING,
                evidence=(
                    "Detected URL terms: "
                    + ", ".join(matched_terms)
                ),
                explanation=(
                    "Some URL components resemble patterns commonly "
                    "associated with account verification, credential "
                    "collection or deceptive promotions."
                ),
                limitations=(
                    "Legitimate websites may use similar terminology. "
                    "Context and additional evidence are required."
                ),
            )
        )

    # Shopping-specific scam patterns
    matched_shopping_scam = [
        term for term in SHOPPING_SCAM_URL_TERMS
        if term in full_url_lower
    ]
    if matched_shopping_scam:
        danger_detected = True
        caution_detected = True
        findings.append(
            _finding(
                check_id="SHOPPING_SCAM_URL",
                check_name="Shopping Scam URL Pattern",
                outcome=SignalOutcome.DANGER,
                evidence=(
                    "Shopping scam URL patterns detected: "
                    + ", ".join(matched_shopping_scam)
                ),
                explanation=(
                    "The URL contains patterns commonly associated with "
                    "shopping scams such as fake prize claims, free product "
                    "giveaways, or lottery fraud."
                ),
            )
        )

    # --------------------------------------------------------
    # 11. EXCESSIVE SUBDOMAINS
    # --------------------------------------------------------

    domain_labels = domain.split(".")

    if len(domain_labels) >= 5:

        caution_detected = True

        findings.append(
            _finding(
                check_id="EXCESSIVE_SUBDOMAINS",
                check_name="Domain Structure",
                outcome=SignalOutcome.WARNING,
                evidence=(
                    f"The hostname contains {len(domain_labels)} labels."
                ),
                explanation=(
                    "An unusually complex hostname can make the actual "
                    "registered domain harder to recognize."
                ),
                limitations=(
                    "Some legitimate services use multiple subdomains. "
                    "This is only a heuristic indicator."
                ),
            )
        )

    # --------------------------------------------------------
    # 12. UNUSUAL URL LENGTH
    # --------------------------------------------------------

    if len(validated_url) > 500:

        caution_detected = True

        findings.append(
            _finding(
                check_id="LONG_URL",
                check_name="URL Length",
                outcome=SignalOutcome.WARNING,
                evidence=f"URL length: {len(validated_url)} characters.",
                explanation=(
                    "The URL is unusually long. Long URLs can contain "
                    "complex tracking parameters or misleading components."
                ),
                limitations=(
                    "Long URLs are also common in legitimate "
                    "e-commerce and affiliate links."
                ),
            )
        )

    # --------------------------------------------------------
    # 13. DNS RESOLUTION INFORMATION
    # --------------------------------------------------------

    if resolved_ips:

        findings.append(
            _finding(
                check_id="DNS_RESOLVED",
                check_name="DNS Resolution",
                outcome=SignalOutcome.PASS,
                evidence=(
                    f"The hostname resolved to {len(resolved_ips)} "
                    "IP address(es)."
                ),
                explanation=(
                    "The domain resolved successfully during the "
                    "initial SSRF validation process."
                ),
                limitations=(
                    "Successful DNS resolution does not establish "
                    "website safety or merchant legitimacy."
                ),
            )
        )

    else:

        caution_detected = True

        findings.append(
            _finding(
                check_id="DNS_UNAVAILABLE",
                check_name="DNS Resolution",
                outcome=SignalOutcome.WARNING,
                evidence="No resolved IP addresses were provided.",
                explanation=(
                    "The security assessment did not receive "
                    "DNS resolution information."
                ),
            )
        )

    # --------------------------------------------------------
    # 14. DOMAIN INTELLIGENCE (typosquatting, TLD, impersonation)
    # --------------------------------------------------------

    domain_intel_findings, domain_caution = analyze_domain_intelligence(validated_url)
    findings.extend(domain_intel_findings)
    if domain_caution:
        caution_detected = True

    # --------------------------------------------------------
    # 15. REDIRECT CHAIN ANALYSIS (if chain is available)
    # --------------------------------------------------------

    if redirect_chain and len(redirect_chain) > 1:
        redirect_analysis = analyze_redirect_chain(
            submitted_url=submitted_url,
            redirect_chain=redirect_chain,
        )

        if redirect_analysis.suspicious_mismatch and redirect_analysis.mismatch_detail:
            caution_detected = True
            findings.append(
                _finding(
                    check_id="REDIRECT_MISMATCH",
                    check_name="Redirect Destination Mismatch",
                    outcome=SignalOutcome.WARNING,
                    evidence=redirect_analysis.mismatch_detail,
                    explanation=(
                        "The submitted URL appeared to link to one merchant "
                        "but resolved to a different destination. This can indicate "
                        "deceptive redirects or domain impersonation."
                    ),
                    limitations=(
                        "Some legitimate platforms use cross-domain redirects "
                        "for affiliate tracking and regional routing."
                    ),
                )
            )

        if redirect_analysis.merchant_name:
            findings.append(
                _finding(
                    check_id="MERCHANT_RESOLVED",
                    check_name="Merchant Resolved from Redirect",
                    outcome=SignalOutcome.INFO,
                    evidence=(
                        f"Final destination identified as: "
                        f"{redirect_analysis.merchant_name} "
                        f"({redirect_analysis.merchant_domain})"
                    ),
                    explanation=(
                        "After following all redirects, the final destination "
                        "was matched to a known shopping platform."
                    ),
                    limitations=(
                        "Merchant identification is based on a static domain list."
                    ),
                )
            )

    # --------------------------------------------------------
    # 16. THREAT INTELLIGENCE RESULTS (if provided)
    # --------------------------------------------------------

    threat_intel_list: List[ThreatIntelligenceResult] = threat_intelligence or []

    for ti_result in threat_intel_list:
        if ti_result.status == "MATCH":
            danger_detected = True
            caution_detected = True
            findings.append(
                _finding(
                    check_id=f"THREAT_INTEL_{ti_result.provider.upper().replace(' ', '_')}",
                    check_name=f"Threat Intelligence: {ti_result.provider}",
                    outcome=SignalOutcome.DANGER,
                    evidence=(
                        f"{ti_result.provider} flagged this URL: "
                        f"{ti_result.details or 'threat match found'}"
                    ),
                    explanation=(
                        f"The URL was matched against the {ti_result.provider} "
                        "threat database and flagged as potentially dangerous. "
                        "Do not proceed to this website."
                    ),
                    limitations=(
                        "Threat intelligence databases may have false positives "
                        "or not yet include very new threats."
                    ),
                )
            )
        elif ti_result.status == "NOT_CONFIGURED":
            findings.append(
                _finding(
                    check_id=f"THREAT_INTEL_{ti_result.provider.upper().replace(' ', '_')}_NC",
                    check_name=f"Threat Intelligence: {ti_result.provider}",
                    outcome=SignalOutcome.INFO,
                    evidence=f"{ti_result.provider}: Not configured.",
                    explanation=(
                        f"{ti_result.provider} check was not performed because "
                        "the API key is not configured. "
                        "An unconfigured provider does not mean the URL is safe."
                    ),
                    limitations=(
                        f"Configure the API key to enable {ti_result.provider} checks."
                    ),
                )
            )
        elif ti_result.status in ("UNAVAILABLE", "ERROR"):
            findings.append(
                _finding(
                    check_id=f"THREAT_INTEL_{ti_result.provider.upper().replace(' ', '_')}_ERR",
                    check_name=f"Threat Intelligence: {ti_result.provider}",
                    outcome=SignalOutcome.INFO,
                    evidence=(
                        f"{ti_result.provider} was unavailable: "
                        f"{ti_result.details or ti_result.status}"
                    ),
                    explanation=(
                        f"{ti_result.provider} could not be checked. "
                        "An unavailable service does not mean the URL is clean."
                    ),
                    limitations=(
                        "Threat intelligence availability depends on external services."
                    ),
                )
            )

    # --------------------------------------------------------
    # 17. FINAL ASSESSMENT
    # --------------------------------------------------------

    if danger_detected:
        status = "DANGEROUS"
        summary = (
            "One or more serious threat indicators were detected. "
            "Proceeding to this URL is strongly discouraged."
        )
    elif caution_detected:
        status = "CAUTION"
        summary = (
            "One or more URL characteristics require additional "
            "verification. This does not automatically mean the "
            "website is malicious."
        )
    else:
        # No threat intelligence provider has been checked yet.
        # Therefore, do not claim that the URL is completely safe.
        status = "UNVERIFIED"
        summary = (
            "No suspicious indicators were detected by the available "
            "local URL checks. External threat intelligence has not "
            "yet been verified, so the URL cannot be declared safe."
        )

    # --------------------------------------------------------
    # 18. RETURN SECURITY ASSESSMENT
    # --------------------------------------------------------

    return LinkSecurityAssessment(
        status=status,
        submitted_url=submitted_url,
        normalized_url=validated_url,
        domain=domain,
        scheme=scheme,
        is_https=(scheme == "https"),
        findings=findings,
        threat_intelligence=threat_intel_list,
        summary=summary,
        checked_at=checked_at,
        disclaimer=DISCLAIMER,
    )
