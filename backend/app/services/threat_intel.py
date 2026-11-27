"""
threat_intel.py
===============
Optional threat intelligence integration for ShopShield AI.

Supported providers:
- Google Safe Browsing (Lookup API v4)
- VirusTotal URL scan (v3)

Requirements:
- API keys stored in environment variables (never hardcoded).
- Missing API keys = NOT_CONFIGURED (not "clean").
- Service unavailable = UNAVAILABLE (not "clean").
- Never expose API keys in responses.
- Never make threat intelligence mandatory for basic functionality.

Status values:
- NOT_CONFIGURED  : API key not set in environment.
- NO_MATCH        : URL checked; no threats found.
- MATCH           : URL matched a known threat.
- UNAVAILABLE     : Service could not be reached.
- ERROR           : An unexpected error occurred.
"""

import os
import hashlib
import json
import base64
from datetime import datetime, timezone
from typing import List, Optional
from urllib.parse import urlparse

import httpx

from backend.app.models.schemas import ThreatIntelligenceResult


# ---------------------------------------------------------------------------
# TIMEOUTS
# ---------------------------------------------------------------------------

THREAT_INTEL_TIMEOUT = httpx.Timeout(connect=4.0, read=6.0, write=4.0, pool=4.0)


# ---------------------------------------------------------------------------
# GOOGLE SAFE BROWSING
# ---------------------------------------------------------------------------

SAFE_BROWSING_API_ENV = "GOOGLE_SAFE_BROWSING_API_KEY"
SAFE_BROWSING_ENDPOINT = (
    "https://safebrowsing.googleapis.com/v4/threatMatches:find"
)

SAFE_BROWSING_THREAT_TYPES = [
    "MALWARE",
    "SOCIAL_ENGINEERING",
    "UNWANTED_SOFTWARE",
    "POTENTIALLY_HARMFUL_APPLICATION",
]


async def check_google_safe_browsing(url: str) -> ThreatIntelligenceResult:
    """
    Check a URL against the Google Safe Browsing Lookup API.

    Returns a ThreatIntelligenceResult with the check status.
    Never raises exceptions — returns ERROR status instead.
    """
    checked_at = datetime.now(timezone.utc).isoformat()
    provider = "Google Safe Browsing"

    api_key = os.environ.get(SAFE_BROWSING_API_ENV, "").strip()

    if not api_key:
        return ThreatIntelligenceResult(
            provider=provider,
            status="NOT_CONFIGURED",
            checked_at=checked_at,
            details=(
                "Google Safe Browsing API key is not configured. "
                f"Set the {SAFE_BROWSING_API_ENV} environment variable to enable this check."
            ),
        )

    payload = {
        "client": {
            "clientId": "shopshield-ai",
            "clientVersion": "1.0.0",
        },
        "threatInfo": {
            "threatTypes": SAFE_BROWSING_THREAT_TYPES,
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": url}],
        },
    }

    try:
        async with httpx.AsyncClient(timeout=THREAT_INTEL_TIMEOUT) as client:
            response = await client.post(
                SAFE_BROWSING_ENDPOINT,
                params={"key": api_key},
                json=payload,
                headers={"Content-Type": "application/json"},
            )

        if response.status_code == 400:
            return ThreatIntelligenceResult(
                provider=provider,
                status="ERROR",
                checked_at=checked_at,
                details="Bad request to Safe Browsing API (HTTP 400). Check API key.",
            )

        if response.status_code == 403:
            return ThreatIntelligenceResult(
                provider=provider,
                status="ERROR",
                checked_at=checked_at,
                details="Safe Browsing API key rejected (HTTP 403). Verify key permissions.",
            )

        if not response.is_success:
            return ThreatIntelligenceResult(
                provider=provider,
                status="UNAVAILABLE",
                checked_at=checked_at,
                details=f"Safe Browsing API returned HTTP {response.status_code}.",
            )

        data = response.json()

        if not data or "matches" not in data:
            return ThreatIntelligenceResult(
                provider=provider,
                status="NO_MATCH",
                checked_at=checked_at,
                details="URL not found in Google Safe Browsing threat database.",
            )

        matched_threats = []
        for match in data.get("matches", []):
            threat_type = match.get("threatType", "UNKNOWN")
            matched_threats.append(threat_type)

        return ThreatIntelligenceResult(
            provider=provider,
            status="MATCH",
            checked_at=checked_at,
            details=(
                f"URL matched {len(matched_threats)} threat(s) in Google Safe Browsing."
            ),
            matched_threats=matched_threats,
        )

    except httpx.TimeoutException:
        return ThreatIntelligenceResult(
            provider=provider,
            status="UNAVAILABLE",
            checked_at=checked_at,
            details="Google Safe Browsing API request timed out.",
        )
    except httpx.RequestError as e:
        return ThreatIntelligenceResult(
            provider=provider,
            status="UNAVAILABLE",
            checked_at=checked_at,
            details=f"Network error reaching Safe Browsing API: {type(e).__name__}",
        )
    except Exception as e:
        return ThreatIntelligenceResult(
            provider=provider,
            status="ERROR",
            checked_at=checked_at,
            details=f"Unexpected error during Safe Browsing check: {type(e).__name__}",
        )


# ---------------------------------------------------------------------------
# VIRUSTOTAL
# ---------------------------------------------------------------------------

VIRUSTOTAL_API_ENV = "VIRUSTOTAL_API_KEY"
VIRUSTOTAL_ENDPOINT = "https://www.virustotal.com/api/v3/urls"


def _vt_url_id(url: str) -> str:
    """VirusTotal URL ID = base64url-encoded URL without padding."""
    return base64.urlsafe_b64encode(url.encode()).decode().rstrip("=")


async def check_virustotal(url: str) -> ThreatIntelligenceResult:
    """
    Check a URL against VirusTotal's URL analysis endpoint.

    Returns a ThreatIntelligenceResult. Never raises exceptions.
    """
    checked_at = datetime.now(timezone.utc).isoformat()
    provider = "VirusTotal"

    api_key = os.environ.get(VIRUSTOTAL_API_ENV, "").strip()

    if not api_key:
        return ThreatIntelligenceResult(
            provider=provider,
            status="NOT_CONFIGURED",
            checked_at=checked_at,
            details=(
                "VirusTotal API key is not configured. "
                f"Set the {VIRUSTOTAL_API_ENV} environment variable to enable this check."
            ),
        )

    url_id = _vt_url_id(url)
    headers = {"x-apikey": api_key}

    try:
        async with httpx.AsyncClient(timeout=THREAT_INTEL_TIMEOUT) as client:
            response = await client.get(
                f"{VIRUSTOTAL_ENDPOINT}/{url_id}",
                headers=headers,
            )

        if response.status_code == 404:
            # URL not in VT database — submit it
            return ThreatIntelligenceResult(
                provider=provider,
                status="NO_MATCH",
                checked_at=checked_at,
                details="URL not found in VirusTotal database.",
            )

        if response.status_code == 401:
            return ThreatIntelligenceResult(
                provider=provider,
                status="ERROR",
                checked_at=checked_at,
                details="VirusTotal API key rejected (HTTP 401). Verify key.",
            )

        if response.status_code == 429:
            return ThreatIntelligenceResult(
                provider=provider,
                status="UNAVAILABLE",
                checked_at=checked_at,
                details="VirusTotal API rate limit reached (HTTP 429).",
            )

        if not response.is_success:
            return ThreatIntelligenceResult(
                provider=provider,
                status="UNAVAILABLE",
                checked_at=checked_at,
                details=f"VirusTotal returned HTTP {response.status_code}.",
            )

        data = response.json()
        stats = (
            data.get("data", {})
            .get("attributes", {})
            .get("last_analysis_stats", {})
        )

        malicious = stats.get("malicious", 0)
        suspicious = stats.get("suspicious", 0)
        total_engines = sum(stats.values()) if stats else 0

        if malicious > 0 or suspicious > 0:
            return ThreatIntelligenceResult(
                provider=provider,
                status="MATCH",
                checked_at=checked_at,
                details=(
                    f"VirusTotal: {malicious} engine(s) flagged as malicious, "
                    f"{suspicious} as suspicious (out of {total_engines} engines)."
                ),
                matched_threats=(
                    ["malicious"] * malicious + ["suspicious"] * suspicious
                )[:10],
            )
        else:
            return ThreatIntelligenceResult(
                provider=provider,
                status="NO_MATCH",
                checked_at=checked_at,
                details=(
                    f"VirusTotal: No engines flagged this URL as malicious "
                    f"({total_engines} engines checked)."
                ),
            )

    except httpx.TimeoutException:
        return ThreatIntelligenceResult(
            provider=provider,
            status="UNAVAILABLE",
            checked_at=checked_at,
            details="VirusTotal API request timed out.",
        )
    except httpx.RequestError as e:
        return ThreatIntelligenceResult(
            provider=provider,
            status="UNAVAILABLE",
            checked_at=checked_at,
            details=f"Network error reaching VirusTotal: {type(e).__name__}",
        )
    except Exception as e:
        return ThreatIntelligenceResult(
            provider=provider,
            status="ERROR",
            checked_at=checked_at,
            details=f"Unexpected error during VirusTotal check: {type(e).__name__}",
        )


# ---------------------------------------------------------------------------
# COMBINED ENTRY POINT
# ---------------------------------------------------------------------------

async def run_threat_intelligence(url: str) -> List[ThreatIntelligenceResult]:
    """
    Run all configured threat intelligence checks for a URL.

    Returns a list of results. Each check runs independently.
    A check that fails does not block other checks.
    Not having any providers configured is not an error.
    """
    results: List[ThreatIntelligenceResult] = []

    # Google Safe Browsing
    gsb_result = await check_google_safe_browsing(url)
    results.append(gsb_result)

    # VirusTotal
    vt_result = await check_virustotal(url)
    results.append(vt_result)

    return results
