"""
redirect_resolver.py
====================
Advanced link intelligence for ShopShield AI.

Responsibilities:
- Detect URL shorteners and tracking links.
- Safely decode destination parameters from tracking / affiliate URLs.
- Identify the actual merchant domain from redirect chains.
- Detect destination mismatches (displayed vs actual domain).
- Never follows unsafe redirects (all candidate URLs are validated).
"""

import re
from typing import Optional, List, Dict, Tuple
from urllib.parse import urlparse, parse_qs, unquote, urljoin


# ---------------------------------------------------------------------------
# 1. KNOWN URL SHORTENER DOMAINS
# ---------------------------------------------------------------------------

SHORTENER_DOMAINS: set = {
    # Generic shorteners
    "bit.ly", "bitly.com", "tinyurl.com", "t.co", "goo.gl",
    "ow.ly", "is.gd", "buff.ly", "rb.gy", "cutt.ly", "shorturl.at",
    "rebrand.ly", "lnkd.in", "trib.al", "tiny.cc", "v.gd",
    "qr.ae", "ad.fly", "adf.ly", "bc.vc", "u.to", "clck.ru",
    "s.id", "shorturl.at", "dl.to",
    # Shopping-specific shorteners
    "amzn.to", "amzn.in", "fkrt.it", "fkrt.cc", "mrprt.in",
    "clnk.in", "shrsl.com", "share.flipkart.com",
    # Indian social commerce
    "in.pricee.com",
    # Telegram-style links
    "t.me",
}


# ---------------------------------------------------------------------------
# 2. KNOWN TRACKING / AFFILIATE REDIRECT SERVICES
# ---------------------------------------------------------------------------

TRACKING_SERVICES: Dict[str, str] = {
    # Key = hostname suffix, Value = description
    "clickserv.com": "Ad click tracker",
    "click.linksynergy.com": "Rakuten affiliate",
    "go.skimresources.com": "Skimlinks affiliate",
    "prf.hn": "Partnerize affiliate",
    "awin1.com": "AWIN affiliate",
    "shareasale.com": "ShareASale affiliate",
    "jdoqocy.com": "Commission Junction",
    "tkqlhce.com": "Commission Junction",
    "emjcd.com": "Commission Junction",
    "lduhtrp.net": "Commission Junction",
    "af.uppromote.com": "UpPromote affiliate",
    "click.dtiserv2.com": "DTI affiliate",
    "api.shopstyle.com": "ShopStyle affiliate",
    "clnk.in": "Cashkaro/affiliate",
    "mrprt.in": "Meesho referral",
    "dl.flipkart.com": "Flipkart deep link",
    "d.flipkart.com": "Flipkart affiliate",
    "affiliate.flipkart.com": "Flipkart affiliate",
}


# ---------------------------------------------------------------------------
# 3. DESTINATION PARAMETER NAMES (priority order)
# ---------------------------------------------------------------------------

DESTINATION_PARAMS: List[str] = [
    "url", "target", "destination", "redirect", "redirect_url",
    "dest", "dl", "deep_link", "continue", "return_url", "returnUrl",
    "redir", "goto", "u", "link", "ref_url", "clickurl", "clickUrl",
    "forward", "out", "site", "domain", "exit", "next",
]


# ---------------------------------------------------------------------------
# 4. KNOWN LEGITIMATE SHOPPING MERCHANTS (for mismatch detection)
# ---------------------------------------------------------------------------

KNOWN_MERCHANTS: Dict[str, str] = {
    # India
    "amazon.in": "Amazon India",
    "flipkart.com": "Flipkart",
    "myntra.com": "Myntra",
    "meesho.com": "Meesho",
    "ajio.com": "AJIO",
    "nykaa.com": "Nykaa",
    "tatacliq.com": "Tata CLiQ",
    "snapdeal.com": "Snapdeal",
    "jiomart.com": "JioMart",
    "croma.com": "Croma",
    "reliancedigital.in": "Reliance Digital",
    "vijaysales.com": "Vijay Sales",
    "firstcry.com": "FirstCry",
    "shopsy.in": "Shopsy",
    "bigbasket.com": "BigBasket",
    "blinkit.com": "Blinkit",
    "zepto.com": "Zepto",
    "swiggy.in": "Swiggy Instamart",
    "pepperfry.com": "Pepperfry",
    "limeroad.com": "LimeRoad",
    "bewakoof.com": "Bewakoof",
    "fynd.com": "Fynd",
    "clovia.com": "Clovia",
    "craftsvilla.com": "Craftsvilla",
    "paytmmall.com": "Paytm Mall",
    "shopclues.com": "ShopClues",
    "infibeam.com": "Infibeam",
    "industrybuying.com": "IndustryBuying",
    "industrybuying.com": "IndustryBuying",
    "purplle.com": "Purplle",
    "mamaearth.in": "Mamaearth",
    "boat-lifestyle.com": "boAt",
    "noise.com": "Noise",
    # International
    "amazon.com": "Amazon US",
    "amazon.co.uk": "Amazon UK",
    "amazon.de": "Amazon DE",
    "amazon.co.jp": "Amazon JP",
    "amazon.ca": "Amazon Canada",
    "amazon.com.au": "Amazon Australia",
    "ebay.com": "eBay",
    "ebay.in": "eBay India",
    "etsy.com": "Etsy",
    "walmart.com": "Walmart",
    "aliexpress.com": "AliExpress",
    "alibaba.com": "Alibaba",
    "temu.com": "Temu",
    "shein.com": "SHEIN",
    "bestbuy.com": "Best Buy",
    "target.com": "Target",
    "newegg.com": "Newegg",
    "chewy.com": "Chewy",
    "wayfair.com": "Wayfair",
    "shopify.com": "Shopify Store",
    "lazada.com": "Lazada",
    "shopee.com": "Shopee",
    "shopee.in": "Shopee India",
    "noon.com": "Noon",
    "jd.com": "JD.com",
    "taobao.com": "Taobao",
    "rakuten.com": "Rakuten",
}


# ---------------------------------------------------------------------------
# 5. MERCHANT IDENTIFICATION
# ---------------------------------------------------------------------------

def identify_merchant(url: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Identify the merchant name from a URL.

    Returns (merchant_name, registered_domain) or (None, None).
    Does NOT require internet access.
    """
    try:
        parsed = urlparse(url)
        hostname = (parsed.hostname or "").lower().rstrip(".")
    except Exception:
        return None, None

    # Strip www prefix
    if hostname.startswith("www."):
        hostname = hostname[4:]

    # Exact match
    if hostname in KNOWN_MERCHANTS:
        return KNOWN_MERCHANTS[hostname], hostname

    # Subdomain match — try progressively shorter suffixes
    parts = hostname.split(".")
    for i in range(len(parts) - 1):
        suffix = ".".join(parts[i:])
        if suffix in KNOWN_MERCHANTS:
            return KNOWN_MERCHANTS[suffix], suffix

    return None, hostname


# ---------------------------------------------------------------------------
# 6. URL SHORTENER / TRACKING DETECTION
# ---------------------------------------------------------------------------

def is_shortener(url: str) -> bool:
    """Return True if the URL uses a known link shortener."""
    try:
        hostname = (urlparse(url).hostname or "").lower().rstrip(".")
        if hostname.startswith("www."):
            hostname = hostname[4:]
        return (
            hostname in SHORTENER_DOMAINS
            or any(hostname.endswith("." + s) for s in SHORTENER_DOMAINS)
        )
    except Exception:
        return False


def is_tracking_link(url: str) -> Tuple[bool, Optional[str]]:
    """
    Return (True, description) if the URL is a known tracking / affiliate service.
    """
    try:
        hostname = (urlparse(url).hostname or "").lower().rstrip(".")
        for service_host, description in TRACKING_SERVICES.items():
            if hostname == service_host or hostname.endswith("." + service_host):
                return True, description
        return False, None
    except Exception:
        return False, None


# ---------------------------------------------------------------------------
# 7. DESTINATION PARAMETER EXTRACTION
# ---------------------------------------------------------------------------

def extract_destination_from_params(url: str) -> Optional[str]:
    """
    Inspect URL query parameters for a hidden destination URL.

    Checks known destination parameter names (url, target, redirect, etc.)
    and returns the first valid-looking destination found.

    Does NOT validate the returned URL — the caller must do SSRF validation.
    """
    try:
        parsed = urlparse(url)
        params = parse_qs(parsed.query, keep_blank_values=False)

        for param_name in DESTINATION_PARAMS:
            # Case-insensitive param check
            for key, values in params.items():
                if key.lower() == param_name.lower() and values:
                    candidate = unquote(values[0].strip())

                    if _looks_like_url(candidate):
                        return candidate

        # Also check if the path itself is a URL (some shorteners use /http://...)
        path = parsed.path
        if path.startswith("/http://") or path.startswith("/https://"):
            candidate = path.lstrip("/")
            if _looks_like_url(candidate):
                return candidate

    except Exception:
        pass

    return None


def _looks_like_url(text: str) -> bool:
    """Quick check to see if a string resembles an HTTP/HTTPS URL."""
    if not text:
        return False
    text = text.strip()
    return text.startswith(("http://", "https://")) and len(text) > 10


# ---------------------------------------------------------------------------
# 8. REDIRECT CHAIN ANALYSIS
# ---------------------------------------------------------------------------

class RedirectAnalysis:
    """Structured result from redirect chain analysis."""

    def __init__(self):
        self.original_url: str = ""
        self.is_shortened: bool = False
        self.is_tracking_link: bool = False
        self.tracking_service: Optional[str] = None
        self.has_embedded_destination: bool = False
        self.embedded_destination: Optional[str] = None
        self.merchant_name: Optional[str] = None
        self.merchant_domain: Optional[str] = None
        self.suspicious_mismatch: bool = False
        self.mismatch_detail: Optional[str] = None
        self.redirect_chain: List[str] = []
        self.final_domain: Optional[str] = None


def analyze_redirect_chain(
    submitted_url: str,
    redirect_chain: List[str],
) -> RedirectAnalysis:
    """
    Analyse an already-resolved redirect chain for shopping intelligence.

    Parameters
    ----------
    submitted_url:
        The URL as originally submitted by the user.
    redirect_chain:
        List of URLs in order (first = submitted, last = final).
        Populated by the fetcher after safe redirect following.

    Returns
    -------
    RedirectAnalysis
        Structured analysis result.
    """
    result = RedirectAnalysis()
    result.original_url = submitted_url
    result.redirect_chain = list(redirect_chain)

    final_url = redirect_chain[-1] if redirect_chain else submitted_url

    # --- Shortened URL detection ---
    result.is_shortened = is_shortener(submitted_url)

    # --- Tracking link detection ---
    is_tracking, tracking_desc = is_tracking_link(submitted_url)
    result.is_tracking_link = is_tracking
    result.tracking_service = tracking_desc

    # --- Embedded destination parameter ---
    embedded = extract_destination_from_params(submitted_url)
    if embedded and _looks_like_url(embedded):
        result.has_embedded_destination = True
        result.embedded_destination = embedded

    # --- Merchant identification from final URL ---
    merchant_name, merchant_domain = identify_merchant(final_url)
    result.merchant_name = merchant_name
    result.merchant_domain = merchant_domain

    try:
        result.final_domain = (urlparse(final_url).hostname or "").lower()
    except Exception:
        result.final_domain = None

    # --- Mismatch detection ---
    # Compare submitted domain vs final domain
    try:
        submitted_host = (urlparse(submitted_url).hostname or "").lower()
        final_host = (urlparse(final_url).hostname or "").lower()

        # Strip www
        submitted_bare = submitted_host.lstrip("www.")
        final_bare = final_host.lstrip("www.")

        # Only flag a mismatch if both domains are known and they differ
        # AND neither is a known shortener or tracking service
        if (
            submitted_bare != final_bare
            and not is_shortener(submitted_url)
            and not is_tracking
            and len(redirect_chain) > 1
        ):
            # Check if submitted URL impersonates a known merchant
            # but redirects to a completely different domain
            submitted_merchant, _ = identify_merchant(submitted_url)
            final_merchant, _ = identify_merchant(final_url)

            if (
                submitted_merchant is not None
                and final_merchant is not None
                and submitted_merchant != final_merchant
            ):
                result.suspicious_mismatch = True
                result.mismatch_detail = (
                    f"Submitted URL appeared to link to {submitted_merchant} "
                    f"but resolved to {final_merchant} ({final_bare})."
                )
            elif (
                submitted_merchant is not None
                and final_merchant is None
                and not is_shortener(submitted_url)
            ):
                result.suspicious_mismatch = True
                result.mismatch_detail = (
                    f"Submitted URL appeared to link to {submitted_merchant} "
                    f"but resolved to an unrecognised domain: {final_bare}."
                )

    except Exception:
        pass

    return result


# ---------------------------------------------------------------------------
# 9. DOMAIN SIMILARITY (for typosquatting detection)
# ---------------------------------------------------------------------------

def levenshtein_distance(a: str, b: str) -> int:
    """Compute the Levenshtein edit distance between two strings."""
    if len(a) < len(b):
        a, b = b, a
    if not b:
        return len(a)

    prev_row = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        curr_row = [i]
        for j, cb in enumerate(b, 1):
            curr_row.append(
                min(
                    prev_row[j] + 1,          # deletion
                    curr_row[j - 1] + 1,      # insertion
                    prev_row[j - 1] + (ca != cb),  # substitution
                )
            )
        prev_row = curr_row

    return prev_row[-1]


# Brands most commonly targeted by typosquatters in India and globally
TYPOSQUAT_TARGETS: List[str] = [
    "amazon", "flipkart", "myntra", "meesho", "ajio", "nykaa",
    "tatacliq", "snapdeal", "jiomart", "croma", "reliancedigital",
    "firstcry", "bigbasket", "zepto", "swiggy", "blinkit",
    "paytm", "phonepe", "googlepay", "razorpay",
    "ebay", "etsy", "walmart", "aliexpress", "alibaba", "temu",
    "shein", "bestbuy", "target", "newegg", "shopify",
]


def detect_typosquatting(hostname: str) -> Tuple[bool, Optional[str], int]:
    """
    Check if a hostname closely resembles a known brand domain.

    Returns (is_suspicious, matched_brand, edit_distance).
    Threshold: edit distance <= 2 for short brands, <= 3 for longer ones.
    """
    try:
        # Normalise — strip www, extract the domain part before TLD
        bare = hostname.lower().rstrip(".")
        if bare.startswith("www."):
            bare = bare[4:]

        # Extract the leftmost label(s) before the TLD
        parts = bare.split(".")
        # Use the second-to-last part as the "name" (e.g., "amaz0n" from "amaz0n.com")
        if len(parts) >= 2:
            domain_name = parts[-2]
        else:
            domain_name = parts[0]

        best_match: Optional[str] = None
        best_dist = 999

        for target in TYPOSQUAT_TARGETS:
            dist = levenshtein_distance(domain_name, target)
            threshold = 2 if len(target) <= 6 else 3
            if dist <= threshold and dist < best_dist:
                best_dist = dist
                best_match = target

        if best_match and best_dist > 0:
            # Exact matches are legitimate — only flag similarities
            return True, best_match, best_dist

        return False, None, 0

    except Exception:
        return False, None, 0


def detect_brand_in_subdomain(hostname: str) -> Tuple[bool, Optional[str]]:
    """
    Detect when a known brand name appears in a subdomain to impersonate it.

    Example: amazon.malicious-site.com
    """
    try:
        bare = hostname.lower().rstrip(".")
        if bare.startswith("www."):
            bare = bare[4:]

        parts = bare.split(".")
        if len(parts) < 3:
            return False, None

        # The subdomain parts (all except the last two labels)
        subdomains = parts[:-2]
        subdomain_text = " ".join(subdomains)

        for brand in TYPOSQUAT_TARGETS:
            if brand in subdomain_text:
                return True, brand

        return False, None

    except Exception:
        return False, None
