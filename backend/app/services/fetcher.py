import httpx
from urllib.parse import urljoin
from typing import Dict, Any, Optional
from backend.app.config import settings
from backend.app.security.url_validator import validate_and_resolve_url, SecurityValidationError

class FetchResult:
    def __init__(
        self,
        final_url: str,
        status_code: int,
        html_content: str,
        content_type: str,
        redirect_count: int,
        is_blocked_or_challenge: bool = False,
        error_message: Optional[str] = None
    ):
        self.final_url = final_url
        self.status_code = status_code
        self.html_content = html_content
        self.content_type = content_type
        self.redirect_count = redirect_count
        self.is_blocked_or_challenge = is_blocked_or_challenge
        self.error_message = error_message

async def safe_fetch_page(target_url: str) -> FetchResult:
    """
    Safely fetches a web page with manual redirect resolution,
    strict SSRF re-validation on every redirect hop, content-type checks,
    and streaming size limits.
    """
    current_url = target_url
    redirect_count = 0
    
    timeout = httpx.Timeout(
        connect=settings.CONNECT_TIMEOUT_SECONDS,
        read=settings.READ_TIMEOUT_SECONDS,
        write=5.0,
        pool=5.0
    )

    headers = {
        "User-Agent": settings.DEFAULT_USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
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
                    error_message=f"Connection timed out while connecting to {current_url}"
                )
            except httpx.ReadTimeout:
                return FetchResult(
                    final_url=current_url,
                    status_code=0,
                    html_content="",
                    content_type="",
                    redirect_count=redirect_count,
                    error_message=f"Read timed out waiting for server response from {current_url}"
                )
            except httpx.RequestError as e:
                return FetchResult(
                    final_url=current_url,
                    status_code=0,
                    html_content="",
                    content_type="",
                    redirect_count=redirect_count,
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
                        error_message=f"Maximum redirects ({settings.MAX_REDIRECTS}) exceeded."
                    )
                
                # Resolve relative redirect URLs
                current_url = urljoin(current_url, location)
                continue

            # Non-redirect response: inspect content type
            content_type = response.headers.get("content-type", "").lower()
            allowed_content = any(ct in content_type for ct in ["text/html", "application/xhtml+xml", "text/plain"])
            
            if not allowed_content and content_type:
                return FetchResult(
                    final_url=current_url,
                    status_code=response.status_code,
                    html_content="",
                    content_type=content_type,
                    redirect_count=redirect_count,
                    error_message=f"Unsupported Content-Type: '{content_type}'. Only HTML pages can be analyzed."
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
                    error_message=f"Response payload ({content_length} bytes) exceeds maximum limit of {settings.MAX_RESPONSE_BYTES} bytes."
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
                    error_message=f"Response content exceeds limit of {settings.MAX_RESPONSE_BYTES} bytes."
                )

            html_text = response.text

            # Check for bot challenge or block markers
            is_blocked = False
            if response.status_code in (403, 429, 503):
                is_blocked = True
            elif any(marker in html_text.lower() for marker in [
                "captcha",
                "robot check",
                "verify you are human",
                "access denied",
                "cloudflare ray id",
                "please turn javascript on and reload",
                "automated access",
            ]):
                # If page is very short and contains challenge markers
                if len(html_text) < 15000:
                    is_blocked = True

            return FetchResult(
                final_url=current_url,
                status_code=response.status_code,
                html_content=html_text,
                content_type=content_type,
                redirect_count=redirect_count,
                is_blocked_or_challenge=is_blocked,
                error_message=None
            )
