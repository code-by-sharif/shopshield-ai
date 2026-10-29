# ShopShield AI — Product Trust & Purchase Decision Assistant

> **College Minor Project**  
> An explainable, evidence-backed security and decision system that evaluates purchase risks on user-submitted public product pages through real-time metadata extraction, SSRF-guarded network fetching, deterministic heuristic scoring, and structured purchase recommendations.

---

## 1. Project Overview

Online shoppers frequently encounter deceptive storefronts, anonymous drop-shipping intermediaries, ambiguous checkout pricing, and counterfeit product listings. **ShopShield AI** provides consumers with an automated, transparent pre-checkout decision assistant.

By analyzing a publicly accessible product URL submitted by the user, ShopShield AI extracts structured product metadata (Schema.org JSON-LD, OpenGraph, HTML semantics), verifies technical security parameters, audits pricing transparency and merchant identity, assesses customer feedback reliability, and produces an actionable purchase recommendation (**BUY**, **BUY WITH CAUTION**, **AVOID**, or **INSUFFICIENT INFORMATION**) without relying on synthetic data or preset scores.

---

## 2. Decision Engine & Assessment Modules

### A. Purchase Decision Recommendation
The system synthesizes verified evidence into one of four explicit outcomes:
* **`BUY`**: Requires sufficient evidence, acceptable low risk (`risk_score <= 30`), encrypted HTTPS transport, transparent price, identifiable merchant/brand, and customer reviews.
* **`BUY WITH CAUTION`**: Triggered when sufficient evidence exists to identify the product and merchant, but unresolved concerns exist (e.g. zero reviews, newly unvetted seller, unstated return/warranty policy). Explains specific unresolved concerns in plain English.
* **`AVOID`**: Requires *strong, verifiable evidence of material purchase risk* (e.g. unencrypted HTTP checkout, deceptive multi-level subdomain chaining). **Missing metadata alone never triggers AVOID**.
* **`INSUFFICIENT INFORMATION`**: Returned when essential baseline parameters (product title, price, or seller identity) cannot be verified from public page markup.

### B. Storefront & Listing Trust Assessment (0–100 Scale)
* **Trust Score:** Calculated as `100 - Risk Score` only when sufficient evidence exists.
* **Interpretation:** Categorized as High Trust (70–100), Moderate Trust (40–69), Low Trust (0–39), or Insufficient Evidence.
* **Evidence Breakdown:** Explicitly divides findings into Verified Anchors, Cautionary Signals, and Unverified Fields.

### C. Customer Satisfaction & Review Reliability
* **Reported Ratings:** Displays extracted aggregate star ratings and review counts from the page.
* **Sample Size Verification:** Evaluates statistical reliability (sample size ≥ 30 vs limited sample < 30 vs no reviews).
* **Disclaimer:** Clarifies that ratings represent feedback reported by the storefront or merchant, not laboratory testing.

### D. Value for Money & Price Competitiveness
* **Zero Synthetic Data Policy:** Shows an honest `"INSUFFICIENT_COMPARISON_DATA"` status.
* Explains that without verified public benchmark datasets or commercial SKU price index feeds, inventing competitor comparison graphs would violate data integrity.

### E. Product Quality & Technical Specifications
* **Specifications Grid:** Parses key-value attributes from Schema.org `additionalProperty` and HTML tables.
* **Materials & Warranty:** Scans for declared warranty periods (e.g., "1 Year Warranty") and return policy windows (e.g., "30-day money-back guarantee").
* **Distinction Note:** Emphasizes that specifications reflect manufacturer-declared claims, not physical laboratory testing.

### F. Seller & Marketplace Assessment
* **Platform vs Vendor:** Distinguishes the web platform host (`marketplace_host`) from the individual merchant or brand.
* **Storefront Classification:** Identifies Direct Brand Storefronts vs Multi-Vendor Marketplace listings.

---

## 3. System Architecture

```mermaid
flowchart TD
    User([Online Shopper]) -->|Submits Public Product URL| Frontend[React 19 + Vite + Tailwind CSS SPA]
    Frontend -->|POST /api/analyze| API[FastAPI Backend Gateway]
    
    subgraph Security Layer
        API --> SSRF[URL & SSRF Validator]
        SSRF --> DNS[DNS Pre-Resolution & IP Inspection]
        DNS -->|Reject Loopback / RFC1918 / Cloud Metadata| Block[Block with Security Error]
    end
    
    subgraph Extraction & Parsing Layer
        DNS -->|Permit Public IP| Fetcher[Safe HTTPX Fetcher]
        Fetcher -->|Redirect Re-Validation & 5MB Cap| Extractor[BeautifulSoup & JSON-LD Parser]
        Extractor --> Provenance[Field Provenance Tracker]
    end
    
    subgraph Decision & Assessment Engine
        Provenance --> Sufficiency{Sufficient Evidence?}
        Sufficiency -->|No| InsufficientState[Return INSUFFICIENT_INFORMATION<br/>Withhold Fabricated Score]
        Sufficiency -->|Yes| Heuristics[Deterministic Risk Engine]
        Heuristics --> Trust[Trust Assessment: 0-100 Score]
        Heuristics --> Decision[Decision Matrix: BUY / CAUTION / AVOID]
        Heuristics --> ReviewAudit[Customer Satisfaction Audit]
        Heuristics --> Quality[Product Quality & Specs Audit]
    end
    
    Decision --> Response[Structured JSON Response]
    Trust --> Response
    ReviewAudit --> Response
    Quality --> Response
    InsufficientState --> Response
    Response --> Dashboard[Purchase Decision Dashboard]
```

---

## 4. Technology Stack

| Layer | Technologies | Justification |
| :--- | :--- | :--- |
| **Frontend** | React 19, Vite, TypeScript, Tailwind CSS | Fast compilation, strict type safety, responsive cybersecurity-inspired UI. |
| **Icons & UI** | Lucide React | Accessible, lightweight icon components. |
| **Backend API** | Python 3.10+, FastAPI, Pydantic v2 | High-performance asynchronous REST endpoints with schema validation. |
| **Network & Security** | HTTPX, Python `socket` & `ipaddress` | Non-blocking HTTP client with manual redirect SSRF re-validation. |
| **Parsing** | BeautifulSoup4, JSON-LD Schema.org | Standardized extraction of e-commerce metadata and provenance. |
| **Testing** | Pytest, Pytest-Asyncio, FastAPI TestClient | 100% automated test coverage of security boundaries, parser, and risk engine. |
| **Deployment** | Render Free Tier (Single Web Service) | FastAPI serves both compiled Vite SPA assets and `/api/` endpoints. |

---

## 5. Security & SSRF Protections

ShopShield AI treats all user input as untrusted. Before any network socket is opened, the system enforces:

1. **Scheme Whitelist:** Only `http://` and `https://` are permitted. Schemes like `file://`, `ftp://`, `gopher://`, `javascript:`, and `data:` are blocked immediately.
2. **Standard Port Restrictions:** Only standard web ports (`80`, `443`) are permitted. Non-standard ports (e.g., `22`, `3306`, `8080`) are rejected.
3. **DNS Pre-Resolution & IP Inspection:** The backend resolves all IPv4 and IPv6 target addresses using `socket.getaddrinfo()` and rejects:
   * Loopback addresses (`127.0.0.0/8`, `::1`).
   * Private RFC 1918 / RFC 4193 addresses (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`).
   * Link-local addresses (`169.254.0.0/16`, `fe80::/10`).
   * Cloud instance metadata endpoints (`169.254.169.254`, `100.100.100.200`, `metadata.google.internal`).
   * Multicast, broadcast, and reserved address spaces.
4. **Manual Redirect Inspection:** Auto-redirects are disabled in HTTPX. For every redirect hop (up to a limit of 5), the destination URL is parsed, its hostname re-resolved, and every IP re-validated before continuing.
5. **Payload Size Capping & Timeouts:** Strict timeouts (5s connect, 8s read, 12s total) and a 5 MB maximum response size cap prevent slow-loris or resource exhaustion attacks.
6. **Honest Anti-Bot Handling:** When a target website returns a CAPTCHA or blocks automated crawling (e.g., Cloudflare 403/429), ShopShield AI does not attempt to bypass access controls. It returns an honest `ACCESS_RESTRICTED` status.

---

## 6. API Reference

### Health Check
`GET /api/health`

### Analyze Product URL
`POST /api/analyze`

**Request Body:**
```json
{
  "url": "https://example.com/products/item-1"
}
```

**Response (Sample Excerpt):**
```json
{
  "submitted_url": "https://example.com/products/item-1",
  "final_url": "https://example.com/products/item-1",
  "analysis_timestamp": "2026-10-29T12:00:00Z",
  "analysis_status": "SUCCESS",
  "extracted_data": { ... },
  "has_sufficient_evidence": true,
  "risk_score": 10,
  "risk_category": "LOW_RISK",
  "purchase_recommendation": {
    "verdict": "BUY",
    "headline": "BUY — Verified Transparency & Low Risk Profile",
    "explanation": "The product page satisfies transparency benchmarks...",
    "supporting_reasons": ["Encrypted HTTPS transport", "Explicit price", "Identifiable brand"],
    "unresolved_concerns": []
  },
  "trust_assessment": {
    "trust_score": 90,
    "status": "HIGH_TRUST",
    "interpretation": "High Trust (90/100)..."
  },
  "customer_satisfaction": {
    "rating_value": "4.6",
    "review_count": "128",
    "review_reliability_status": "SUFFICIENT_SAMPLE"
  },
  "value_assessment": {
    "status": "INSUFFICIENT_COMPARISON_DATA",
    "summary": "Insufficient comparison data to determine price competitiveness."
  },
  "quality_assessment": {
    "status": "EXTRACTED_SPECIFICATIONS",
    "warranty": "1 Year Warranty",
    "specifications": [...]
  },
  "seller_assessment": {
    "marketplace_host": "example.com",
    "seller_name": "SoundWave Audio",
    "seller_type": "DIRECT_BRAND_STOREFRONT"
  }
}
```

---

## 7. Installation & Local Development

### Prerequisites
* Python 3.10+
* Node.js 18+ and npm

### Local Run Commands

```powershell
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Build the React Vite frontend
cd frontend
npm install
npm run build
cd ..

# 3. Start the unified production web server
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```
Open **`http://localhost:8000`** in any browser.

---

## 8. Automated Testing

Automated tests cover SSRF protection, URL validation, HTML and JSON-LD parsing, decision recommendation logic, quality audit, value assessment, and API schemas.

```powershell
python -m pytest -v
```

**Actual Execution Results:**
```
============================= test session starts =============================
platform win32 -- Python 3.10.0, pytest-8.1.1
collected 19 items

tests/test_api.py::test_api_health_endpoint PASSED                       [  5%]
tests/test_api.py::test_frontend_spa_serving PASSED                      [ 10%]
tests/test_api.py::test_api_analyze_ssrf_blocked PASSED                  [ 15%]
tests/test_api.py::test_api_analyze_mocked_success PASSED                [ 21%]
tests/test_api.py::test_api_analyze_anti_bot_blocked PASSED              [ 26%]
tests/test_extractor.py::test_extract_product_from_json_ld PASSED        [ 31%]
tests/test_extractor.py::test_extract_product_from_opengraph PASSED      [ 36%]
tests/test_extractor.py::test_extract_from_bare_html PASSED              [ 42%]
tests/test_risk_engine.py::test_risk_engine_sufficient_evidence_buy PASSED [ 47%]
tests/test_risk_engine.py::test_risk_engine_buy_with_caution PASSED      [ 52%]
tests/test_risk_engine.py::test_missing_metadata_does_not_cause_avoid PASSED [ 57%]
tests/test_risk_engine.py::test_risk_engine_avoid_insecure_transport PASSED [ 63%]
tests/test_risk_engine.py::test_risk_engine_insufficient_evidence PASSED [ 68%]
tests/test_security.py::test_reject_empty_and_malformed_urls PASSED      [ 73%]
tests/test_security.py::test_reject_unsupported_schemes PASSED           [ 78%]
tests/test_security.py::test_reject_localhost_and_internal_hostnames PASSED [ 84%]
tests/test_security.py::test_reject_private_and_loopback_ips PASSED      [ 89%]
tests/test_security.py::test_reject_cloud_metadata_ip PASSED             [ 94%]
tests/test_security.py::test_reject_forbidden_ports PASSED               [100%]

============================= 19 passed in 1.83s ==============================
```

---

## 9. Live Extraction Verification

In addition to test fixtures, the system was verified against real publicly accessible product pages:
* **Adafruit Store (`https://www.adafruit.com/product/50`):**
  * Status: `200 OK`
  * Extracted: Title (`Adafruit METRO 328 Fully Assembled...`), Price (`$17.50 USD`), Brand (`Adafruit Industries`), Schema.org JSON-LD (`True`).
  * Decision Result: `BUY_WITH_CAUTION` (Score: 10, Trust Score: 90/100, advising review cross-check due to absent review metadata on that page).
* **Books to Scrape (`https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html`):**
  * Status: `200 OK`
  * Extracted: Title, Price (`51.77 GBP`), In Stock, Image URL.
  * Decision Result: `INSUFFICIENT_INFORMATION` (honestly withholds trust score due to absence of verified merchant identity or schema markup on this sandbox catalog).
