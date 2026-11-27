"""
fetcher.py
==========
Safe HTTP page fetcher for ShopShield AI.

Features:
- Manual redirect resolution with SSRF re-validation at every hop.
- Decodes embedded destination parameters from tracking/affiliate URLs.
- Tracks redirect chains.
- Detects URL shorteners, tracking services.
- Detects bot-challenge/CAPTCHA responses.
- Enforces content-type, size, timeout and redirect-count limits.
- Never executes JavaScript or downloads files.
- Respects robots-equivalent limits (no bypass of CAPTCHAs or logins).
"""

import httpx
from urllib.parse import urljoin, urlparse
from typing import Dict, Any, Optional, List

from backend.app.config import settings
from backend.app.security.url_validator import validate_and_resolve_url, SecurityValidationError
from backend.app.services.redirect_resolver import (
    is_shortener,
    is_tracking_link,
    extract_destination_from_params,
    SHORTENER_DOMAINS,
)


class FetchResult:
    def __init__(
        self,
        final_url: str,
        status_code: int,
        html_content: str,
        content_type: str,
        redirect_count: int,
        redirect_chain: Optional[List[str]] = None,
        is_shortened_url: bool = False,
        is_blocked_or_challenge: bool = False,
        restriction_type: Optional[str] = None,
        error_message: Optional[str] = None
    ):
        self.final_url = final_url
        self.status_code = status_code
        self.html_content = html_content
        self.content_type = content_type
        self.redirect_count = redirect_count
        self.redirect_chain = redirect_chain or [final_url]
        self.is_shortened_url = is_shortened_url
        self.is_blocked_or_challenge = is_blocked_or_challenge
        self.restriction_type = restriction_type
        self.error_message = error_message


async def safe_fetch_page(target_url: str) -> FetchResult:
    """
    Safely fetches a web page with:
    - Manual redirect resolution (with SSRF re-validation on every hop).
    - Affiliate / tracking URL destination extraction.
    - Content-type and size enforcement.
    - Redirect chain tracking.
    - Shortened URL detection.
    - Bot-challenge detection.
    """
    current_url = target_url
    redirect_chain: List[str] = [target_url]
    redirect_count = 0

    parsed_init = urlparse(target_url)
    init_host = parsed_init.netloc.lower()
    is_shortened = is_shortener(target_url)

    # Check if the initial URL has an embedded destination parameter
    embedded_dest = extract_destination_from_params(target_url)
    if embedded_dest:
        try:
            # Validate the embedded destination before following it
            validated_embedded, _ = validate_and_resolve_url(embedded_dest)
            # Only follow the embedded destination if validation passed
            current_url = validated_embedded
            redirect_chain.append(current_url)
            redirect_count += 1
            is_shortened = True  # Treated like a redirect
        except SecurityValidationError:
            # Embedded destination failed security check — continue with original
            pass

    timeout = httpx.Timeout(
        connect=settings.CONNECT_TIMEOUT_SECONDS,
        read=settings.READ_TIMEOUT_SECONDS,
        write=5.0,
        pool=5.0
    )

    headers = {
        "User-Agent": settings.DEFAULT_USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9,hi;q=0.8",
        "Cache-Control": "no-cache",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
    }

    async with httpx.AsyncClient(timeout=timeout, verify=True, follow_redirects=False) as client:
        while True:
            # Re-validate the URL at every hop against SSRF/private networks
            sanitized_url, _ = validate_and_resolve_url(current_url)

            try:
                response = await client.get(sanitized_url, headers=headers)
            except httpx.ConnectTimeout:
                return FetchResult(
                    final_url=current_url,
                    status_code=0,
                    html_content="",
                    content_type="",
                    redirect_count=redirect_count,
                    redirect_chain=redirect_chain,
                    is_shortened_url=is_shortened or redirect_count > 0,
                    error_message=f"Connection timed out while connecting to {current_url}"
                )
            except httpx.ReadTimeout:
                return FetchResult(
                    final_url=current_url,
                    status_code=0,
                    html_content="",
                    content_type="",
                    redirect_count=redirect_count,
                    redirect_chain=redirect_chain,
                    is_shortened_url=is_shortened or redirect_count > 0,
                    error_message=f"Read timed out waiting for server response from {current_url}"
                )
            except httpx.RequestError as e:
                return FetchResult(
                    final_url=current_url,
                    status_code=0,
                    html_content="",
                    content_type="",
                    redirect_count=redirect_count,
                    redirect_chain=redirect_chain,
                    is_shortened_url=is_shortened or redirect_count > 0,
                    error_message=f"Network request error: {str(e)}"
                )

            # Check redirect status
            if response.status_code in (301, 302, 303, 307, 308):
                location = response.headers.get("location")
                if not location:
                    return FetchResult(
                        final_url=current_url,
                        status_code=response.status_code,
                        html_content="",
                        content_type="",
                        redirect_count=redirect_count,
                        redirect_chain=redirect_chain,
                        is_shortened_url=is_shortened or redirect_count > 0,
                        error_message="Redirect response missing Location header."
                    )

                redirect_count += 1
                if redirect_count > settings.MAX_REDIRECTS:
                    return FetchResult(
                        final_url=current_url,
                        status_code=response.status_code,
                        html_content="",
                        content_type="",
                        redirect_count=redirect_count,
                        redirect_chain=redirect_chain,
                        is_shortened_url=is_shortened or redirect_count > 0,
                        error_message=f"Maximum redirects ({settings.MAX_REDIRECTS}) exceeded."
                    )

                # Resolve relative redirect URLs
                current_url = urljoin(current_url, location)
                redirect_chain.append(current_url)
                continue

            # Non-redirect response: inspect content type
            content_type = response.headers.get("content-type", "").lower()
            allowed_content = any(ct in content_type for ct in [
                "text/html",
                "application/xhtml+xml",
                "text/plain"
            ])

            if not allowed_content and content_type:
                return FetchResult(
                    final_url=current_url,
                    status_code=response.status_code,
                    html_content="",
                    content_type=content_type,
                    redirect_count=redirect_count,
                    redirect_chain=redirect_chain,
                    is_shortened_url=is_shortened or redirect_count > 0,
                    error_message=(
                        f"Unsupported Content-Type: '{content_type}'. "
                        "Only HTML pages can be analyzed."
                    )
                )

            # Size limit check
            content_length = response.headers.get("content-length")
            if content_length and int(content_length) > settings.MAX_RESPONSE_BYTES:
                return FetchResult(
                    final_url=current_url,
                    status_code=response.status_code,
                    html_content="",
                    content_type=content_type,
                    redirect_count=redirect_count,
                    redirect_chain=redirect_chain,
                    is_shortened_url=is_shortened or redirect_count > 0,
                    error_message=(
                        f"Response payload ({content_length} bytes) exceeds "
                        f"maximum limit of {settings.MAX_RESPONSE_BYTES} bytes."
                    )
                )

            # Text content
            body_bytes = response.content
            if len(body_bytes) > settings.MAX_RESPONSE_BYTES:
                return FetchResult(
                    final_url=current_url,
                    status_code=response.status_code,
                    html_content="",
                    content_type=content_type,
                    redirect_count=redirect_count,
                    redirect_chain=redirect_chain,
                    is_shortened_url=is_shortened or redirect_count > 0,
                    error_message=(
                        f"Response content exceeds limit of {settings.MAX_RESPONSE_BYTES} bytes."
                    )
                )

            html_text = response.text

            # Check for bot challenge or block markers
            is_blocked = False
            restriction_type = None

            if response.status_code == 403:
                is_blocked = True
                restriction_type = "HTTP_403_FORBIDDEN"
            elif response.status_code == 429:
                is_blocked = True
                restriction_type = "HTTP_429_RATE_LIMITED"
            elif response.status_code == 404:
                return FetchResult(
                    final_url=current_url,
                    status_code=404,
                    html_content="",
                    content_type=content_type,
                    redirect_count=redirect_count,
                    redirect_chain=redirect_chain,
                    is_shortened_url=is_shortened or redirect_count > 0,
                    error_message="The requested page was not found (HTTP 404)."
                )
            elif response.status_code == 503 and any(
                m in html_text.lower()
                for m in ["cloudflare", "ddos", "shield"]
            ):
                is_blocked = True
                restriction_type = "CLOUDFLARE_CHALLENGE"
            elif any(marker in html_text.lower() for marker in [
                "captcha",
                "robot check",
                "verify you are human",
                "automated access",
                "are you a human",
                "human verification",
            ]):
                if len(html_text) < 25000:
                    is_blocked = True
                    restriction_type = "CAPTCHA_CHALLENGE"
            elif "cloudflare ray id" in html_text.lower() and len(html_text) < 25000:
                is_blocked = True
                restriction_type = "CLOUDFLARE_CHALLENGE"

            return FetchResult(
                final_url=current_url,
                status_code=response.status_code,
                html_content=html_text,
                content_type=content_type,
                redirect_count=redirect_count,
                redirect_chain=redirect_chain,
                is_shortened_url=is_shortened or redirect_count > 0,
                is_blocked_or_challenge=is_blocked,
                restriction_type=restriction_type,
                error_message=None
            )
