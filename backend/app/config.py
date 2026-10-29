import os
from typing import Set

class Settings:
    PROJECT_NAME: str = "ShopShield AI"
    VERSION: str = "1.0.0"
    DESCRIPTION: str = "AI-Powered Product Trust & Purchase Risk Assessment System"
    
    # Server settings
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    
    # Security & Scraping constraints
    MAX_REDIRECTS: int = 5
    CONNECT_TIMEOUT_SECONDS: float = 5.0
    READ_TIMEOUT_SECONDS: float = 8.0
    TOTAL_TIMEOUT_SECONDS: float = 12.0
    MAX_RESPONSE_BYTES: int = 5 * 1024 * 1024  # 5 MB
    ALLOWED_SCHEMES: Set[str] = {"http", "https"}
    
    # User-Agent for public page fetching
    DEFAULT_USER_AGENT: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36 (ShopShieldAI/1.0; College Minor Project Security Analyzer)"
    )
    
    # Static files directory for production React build
    FRONTEND_DIST_DIR: str = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist")
    )

settings = Settings()
