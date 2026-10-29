# ShopShield AI — Product Trust & Purchase Risk Assessment System

> **College Minor Project**  
> An explainable, evidence-backed security system that evaluates purchase risks on user-submitted public product pages through real-time metadata extraction, SSRF-guarded network fetching, and deterministic rule-based heuristic scoring.

---

## 1. Project Overview

Online shoppers frequently encounter deceptive e-commerce storefronts, anonymous drop-shipping intermediaries, ambiguous checkout pricing, and counterfeit product listings. **ShopShield AI** provides consumers with an automated, transparent pre-checkout evaluation tool.

By analyzing a publicly accessible product URL submitted by the user, ShopShield AI extracts structured product metadata (Schema.org JSON-LD, OpenGraph, HTML semantics), verifies technical security parameters, audits pricing transparency and merchant identity, and produces an explainable risk evaluation without relying on synthetic or pre-generated scores.

---

## 2. Problem Statement

Conventional browser warning systems only trigger on domain blocklists (such as known malware or registered phishing hosts). They fail to identify:
1. Newly registered storefronts that lack identifiable merchant contact details.
2. Insecure or unencrypted checkout flows.
3. Ambiguous pricing structures where final currency or price is obscured from standard markup.
4. Anonymous sellers without verified brand provenance or customer feedback.

Most commercial "AI score" tools fabricate arbitrary trust percentages or hallucinate review authenticity. ShopShield AI solves this by adhering to **zero synthetic data**: every finding is tied to extracted empirical evidence, and an explicit **"Insufficient Evidence"** status is returned whenever data is inadequate to calculate a responsible score.

---

## 3. System Architecture

```mermaid
flowchart TD
    User([Online Shopper]) -->|Submits Public Product URL| Frontend[React + Vite + Tailwind CSS SPA]
    Frontend -->|POST /api/analyze| API[FastAPI Backend Gateway]
    
    subgraph Security Layer
        API --> SSRF[URL & SSRF Validator]
        SSRF --> DNS[DNS Resolution & IP Inspection]
        DNS -->|Reject Loopback / RFC1918 / Metadata| Block[Block with Security Error]
    end
    
    subgraph Ingestion & Extraction Layer
        DNS -->|Permit Public IP| Fetcher[Safe HTTPX Fetcher]
        Fetcher -->|Redirect Re-Validation & Size Cap| Extractor[BeautifulSoup & JSON-LD Parser]
        Extractor --> Provenance[Field Provenance Tracker]
    end
    
    subgraph Explainable Risk Engine
        Provenance --> Sufficiency{Sufficient Evidence?}
        Sufficiency -->|No| InsufficientState[Return INSUFFICIENT_EVIDENCE<br/>No Fabricated Score]
        Sufficiency -->|Yes| Heuristics[Deterministic Heuristic Evaluator]
        Heuristics --> Scoring[Weighted Score Calculation<br/>0 - 100 Risk Index]
    end
    
    Scoring --> Response[Structured JSON Response]
    InsufficientState --> Response
    Response --> Dashboard[Interactive Results Dashboard]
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
2. **Standard Port Restrictions:** Only standard web ports (`80`, `443`) are permitted. Non-standard ports (e.g., `22`, `3306`, `8080`) are rejected to prevent internal network scanning.
3. **DNS Pre-Resolution & IP Inspection:** The backend resolves all IPv4 and IPv6 target addresses using `socket.getaddrinfo()` and rejects:
   - Loopback addresses (`127.0.0.0/8`, `::1`).
   - Private RFC1918 / RFC4193 addresses (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`).
   - Link-local addresses (`169.254.0.0/16`, `fe80::/10`).
   - Cloud instance metadata endpoints (`169.254.169.254`, `100.100.100.200`, `metadata.google.internal`).
   - Multicast, broadcast, and reserved address spaces.
4. **Manual Redirect Inspection:** Auto-redirects are disabled in HTTPX. For every redirect hop (up to a limit of 5), the destination URL is parsed, its hostname re-resolved, and every IP re-validated before continuing.
5. **Payload Size Capping & Timeouts:** Strict timeouts (5s connect, 8s read, 12s total) and a 5 MB maximum response size cap prevent slow-loris or resource exhaustion attacks.
6. **Honest Anti-Bot Handling:** When a target website returns a CAPTCHA or blocks automated crawling (e.g., Cloudflare 403/429), ShopShield AI does not attempt to bypass access controls. It returns an honest `ACCESS_RESTRICTED` status.

---

## 6. Deterministic Risk Engine & Scoring Methodology

The risk engine uses a transparent, deterministic mathematical model:

### Baseline & Scale
- **Base Score:** 50 (neutral starting point).
- **Final Range:** Clamped between `0` and `100`.
- **Low Risk (0 - 30):** High degree of verified transparency; standard purchasing precautions apply.
- **Medium Risk (31 - 60):** Missing merchant metadata or unverified seller attributes; elevated caution advised.
- **High Risk (61 - 100):** Serious technical vulnerabilities (e.g., unencrypted HTTP checkout) or anomalous domain structure.

### Evaluated Signals

| Signal ID | Category | Condition | Impact |
| :--- | :--- | :--- | :--- |
| `SEC-01` | Technical Security | URL uses encrypted `https://` protocol | -15 pts |
| `SEC-01` | Technical Security | URL uses unencrypted `http://` protocol | +35 pts |
| `DOM-01` | Domain Structure | Standard hostname hierarchy | -5 pts |
| `DOM-01` | Domain Structure | Excessive subdomains (>4) or hyphen stuffing (≥3) | +20 pts |
| `META-01`| Content Integrity | Valid Schema.org JSON-LD `Product` markup found | -10 pts |
| `META-01`| Content Integrity | Missing structured product schema | +5 pts |
| `PRC-01` | Pricing Clarity | Explicit listed price and currency extracted | -10 pts |
| `PRC-01` | Pricing Clarity | Price missing or ambiguous on product page | +15 pts |
| `ID-01`  | Identity | Verified seller, manufacturer, or brand declared | -10 pts |
| `ID-01`  | Identity | Unspecified or anonymous merchant | +15 pts |
| `SOC-01` | Social Proof | Customer reviews or aggregate ratings present | -10 pts |
| `SOC-01` | Social Proof | Zero public reviews or unvetted new listing | +10 pts |

### Evidence Sufficiency Policy
A score is **only calculated** if:
1. A valid product title is extracted, AND
2. At least two supporting parameters (Price, Seller, Structured Schema, or Reviews) are verified.

If these criteria are not met, the system returns:
```json
{
  "analysis_status": "INSUFFICIENT_EVIDENCE",
  "has_sufficient_evidence": false,
  "risk_score": null,
  "risk_category": "INSUFFICIENT_EVIDENCE",
  "risk_summary": "Insufficient data for a reliable assessment. The page does not expose enough verifiable product or merchant signals."
}
```

---

## 7. API Reference

### Health Check
`GET /api/health`

**Response:**
```json
{
  "status": "healthy",
  "project": "ShopShield AI",
  "version": "1.0.0",
  "timestamp": "2026-10-29T06:00:00Z"
}
```

### Analyze Product URL
`POST /api/analyze`

**Request Body:**
```json
{
  "url": "https://example.com/products/item-1"
}
```

**Response (Sample):**
```json
{
  "submitted_url": "https://example.com/products/item-1",
  "final_url": "https://example.com/products/item-1",
  "analysis_timestamp": "2026-10-29T06:00:00Z",
  "analysis_status": "SUCCESS",
  "http_status_code": 200,
  "error_code": null,
  "error_message": null,
  "extracted_data": {
    "title": { "value": "Wireless Pro Headphones", "status": "AVAILABLE", "source_method": "Schema.org JSON-LD (Product.name)" },
    "price": { "value": "199.99", "status": "AVAILABLE", "source_method": "Schema.org JSON-LD (offers.price)" },
    "currency": { "value": "USD", "status": "AVAILABLE", "source_method": "Schema.org / Meta Currency Tag" },
    "seller": { "value": "SoundWave Audio", "status": "AVAILABLE", "source_method": "Schema.org JSON-LD (Product.brand.name)" },
    "rating": { "value": "4.6", "status": "AVAILABLE", "source_method": "Schema.org JSON-LD (aggregateRating.ratingValue)" },
    "review_count": { "value": "128", "status": "AVAILABLE", "source_method": "Schema.org & Meta Tags" },
    "availability": { "value": "In Stock", "status": "AVAILABLE", "source_method": "Schema.org / Meta Availability" },
    "domain": { "value": "example.com", "status": "AVAILABLE", "source_method": "URL Analysis" },
    "is_https": true,
    "has_structured_data": true
  },
  "has_sufficient_evidence": true,
  "risk_score": 10,
  "risk_category": "LOW_RISK",
  "risk_summary": "Low Risk (Score: 10/100). The page exhibits multiple verifiable trust signals...",
  "signals": [...],
  "precautions": [...]
}
```

---

## 8. Installation & Local Development

### Prerequisites
- Python 3.10+
- Node.js 18+ and npm

### Local Setup Instructions

1. **Clone the repository:**
   ```bash
   git clone https://github.com/<your-username>/shopshield-ai.git
   cd shopshield-ai
   ```

2. **Install Python backend dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Install and build React frontend:**
   ```bash
   cd frontend
   npm install
   npm run build
   cd ..
   ```

4. **Run the production web server:**
   ```bash
   uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
   ```
   Open `http://localhost:8000` in your browser. FastAPI automatically serves the compiled SPA frontend and API endpoints from a single port!

5. **Alternative: Run in split development mode:**
   - Backend: `uvicorn backend.app.main:app --reload --port 8000`
   - Frontend: `cd frontend && npm run dev` (Vite dev server with `/api` proxy at `http://localhost:5173`)

---

## 9. Automated Testing

Automated tests cover SSRF protection, URL validation, HTML and JSON-LD parsing, risk engine scoring, and API response schemas.

**Run tests with Pytest:**
```bash
python -m pytest -v
```

**Actual Execution Results:**
```
============================= test session starts =============================
platform win32 -- Python 3.10.0, pytest-8.1.1
collected 17 items

tests/test_api.py::test_api_health_endpoint PASSED                       [  5%]
tests/test_api.py::test_frontend_spa_serving PASSED                      [ 11%]
tests/test_api.py::test_api_analyze_ssrf_blocked PASSED                  [ 17%]
tests/test_api.py::test_api_analyze_mocked_success PASSED                [ 23%]
tests/test_api.py::test_api_analyze_anti_bot_blocked PASSED              [ 29%]
tests/test_extractor.py::test_extract_product_from_json_ld PASSED        [ 35%]
tests/test_extractor.py::test_extract_product_from_opengraph PASSED      [ 41%]
tests/test_extractor.py::test_extract_from_bare_html PASSED              [ 47%]
tests/test_risk_engine.py::test_risk_engine_sufficient_evidence PASSED   [ 52%]
tests/test_risk_engine.py::test_risk_engine_insufficient_evidence PASSED [ 58%]
tests/test_risk_engine.py::test_http_insecure_transport_impact PASSED    [ 64%]
tests/test_security.py::test_reject_empty_and_malformed_urls PASSED      [ 70%]
tests/test_security.py::test_reject_unsupported_schemes PASSED           [ 76%]
tests/test_security.py::test_reject_localhost_and_internal_hostnames PASSED [ 82%]
tests/test_security.py::test_reject_private_and_loopback_ips PASSED      [ 88%]
tests/test_security.py::test_reject_cloud_metadata_ip PASSED             [ 94%]
tests/test_security.py::test_reject_forbidden_ports PASSED               [100%]

============================= 17 passed in 1.61s ==============================
```

---

## 10. Free Deployment Guide (Render)

ShopShield AI is preconfigured for 1-click deployment on Render's free web service tier.

### Option A: Using Render Web Dashboard
1. Push this repository to GitHub.
2. Sign in to [Render](https://render.com) (free account).
3. Click **New +** -> **Web Service**.
4. Connect your GitHub repository.
5. Configure settings:
   - **Environment:** `Python`
   - **Build Command:** `bash build.sh`
   - **Start Command:** `uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT`
   - **Plan:** Free
6. Click **Deploy Web Service**.

### Option B: Using Render Blueprint (`render.yaml`)
1. Push repository to GitHub.
2. Go to Render Dashboard -> **Blueprints** -> **New Blueprint Instance**.
3. Select this repository. Render automatically reads `render.yaml` and provisions the service.

---

## 11. Known Limitations & Future Roadmap

1. **Anti-Bot & CAPTCHA Restrictons:** Major platforms (e.g., Amazon, Walmart) actively challenge server IP addresses with CAPTCHAs. ShopShield AI adheres to ethical scraping standards and does not bypass bot verification.
2. **Client-Side SPA Stores:** Websites rendered entirely via client-side JavaScript without SSR or OpenGraph meta tags may yield limited HTML attributes.
3. **Future AI/ML Enhancements:**
   - Integrate an offline supervised classification model (Random Forest / Logistic Regression) trained on a verified, labeled dataset of authentic vs. fraudulent merchant websites once a suitable dataset is established.
   - Optical Character Recognition (OCR) for merchant logos and watermarked product imagery.

---

## 12. Academic Integrity Disclaimer

ShopShield AI is an academic prototype developed for a college minor project review. The risk engine is **rule-based and heuristic**; it does not claim to be a statistically trained predictive AI model. It does not fabricate training data, preset accuracy metrics, or artificial trust numbers.
