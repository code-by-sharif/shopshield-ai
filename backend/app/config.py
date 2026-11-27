import os
from typing import Set

class Settings:
    PROJECT_NAME: str = "ShopShield AI"
    VERSION: str = "1.1.0"
    DESCRIPTION: str = (
        "Universal Shopping Link Analyzer & Scam Detection System. "
        "Analyze shopping links from any source: Telegram, WhatsApp, Instagram, "
        "SMS, email, affiliate links, or direct URLs."
    )

    # Server settings
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")

    # Security & Scraping constraints
    MAX_REDIRECTS: int = 8
    CONNECT_TIMEOUT_SECONDS: float = 5.0
    READ_TIMEOUT_SECONDS: float = 10.0
    TOTAL_TIMEOUT_SECONDS: float = 15.0
    MAX_RESPONSE_BYTES: int = 5 * 1024 * 1024  # 5 MB
    ALLOWED_SCHEMES: Set[str] = {"http", "https"}

    # User-Agent for public page fetching
    DEFAULT_USER_AGENT: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36 (ShopShieldAI/1.1; Shopping Scam Detector)"
    )

    # Static files directory for production React build
    FRONTEND_DIST_DIR: str = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist")
    )

    # -------------------------------------------------------------------------
    # OPTIONAL THREAT INTELLIGENCE API KEYS
    # Store in environment variables. Never hardcode.
    # -------------------------------------------------------------------------

    # Google Safe Browsing API key
    # Obtain from: https://developers.google.com/safe-browsing/v4/get-started
    GOOGLE_SAFE_BROWSING_API_KEY: str = os.getenv(
        "GOOGLE_SAFE_BROWSING_API_KEY", ""
    )

    # VirusTotal API key (free tier available)
    # Obtain from: https://www.virustotal.com/gui/my-apikey
    VIRUSTOTAL_API_KEY: str = os.getenv("VIRUSTOTAL_API_KEY", "")

    # Whether to run threat intelligence on every analysis request
    # (can be disabled to reduce latency if keys are configured but not needed)
    ENABLE_THREAT_INTEL: bool = (
        os.getenv("ENABLE_THREAT_INTEL", "true").lower() == "true"
    )

settings = Settings()
