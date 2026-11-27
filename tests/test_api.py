from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services.fetcher import FetchResult
from tests.test_extractor import SAMPLE_JSON_LD_HTML


client = TestClient(app)


def test_api_health_endpoint():
    response = client.get("/api/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"
    assert data["project"] == "ShopShield AI"


def test_frontend_spa_serving():
    response = client.get("/")

    assert response.status_code == 200
    assert "<!doctype html>" in response.text.lower()
    assert "ShopShield AI" in response.text


def test_api_analyze_ssrf_blocked():
    payload = {"url": "http://127.0.0.1/private"}

    response = client.post("/api/analyze", json=payload)

    assert response.status_code == 200

    data = response.json()

    assert data["analysis_status"] == "ERROR"
    assert data["error_code"] == "SSRF_BLOCKED_IP"
    assert data["has_sufficient_evidence"] is False
    assert data["risk_score"] is None


def test_api_analyze_mocked_success():
    mock_result = FetchResult(
        final_url="https://verified-store.com/item",
        status_code=200,
        html_content=SAMPLE_JSON_LD_HTML,
        content_type="text/html; charset=utf-8",
        redirect_count=0,
    )

    with patch(
        "backend.app.api.routes.validate_and_resolve_url",
        return_value=(
            "https://verified-store.com/item",
            ["93.184.216.34"],
        ),
    ):
        with patch(
            "backend.app.api.routes.safe_fetch_page",
            return_value=mock_result,
        ):
            response = client.post(
                "/api/analyze",
                json={
                    "url": "https://verified-store.com/item"
                },
            )

    assert response.status_code == 200

    data = response.json()

    assert data["analysis_status"] == "SUCCESS"
    assert data["has_sufficient_evidence"] is True
    assert data["risk_score"] is not None

    # Product extraction
    assert (
        data["extracted_data"]["title"]["value"]
        == "Wireless Pro Headphones"
    )

    assert (
        data["extracted_data"]["price"]["value"]
        == "199.99"
    )

    assert len(data["signals"]) > 0

    # Listing evidence alone must not produce an automatic BUY.
    assert (
        data["purchase_recommendation"]["verdict"]
        == "BUY_WITH_CAUTION"
    )

    # Independent merchant verification is not implemented yet.
    assert data["trust_assessment"]["trust_score"] is None

    assert (
        data["trust_assessment"]["status"]
        == "NOT_INDEPENDENTLY_VERIFIED"
    )

    # Value assessment
    assert (
        data["value_assessment"]["status"]
        == "INSUFFICIENT_COMPARISON_DATA"
    )

    # Quality assessment
    assert (
        data["quality_assessment"]["status"]
        == "EXTRACTED_SPECIFICATIONS"
    )


def test_api_analyze_anti_bot_blocked():
    mock_blocked = FetchResult(
        final_url="https://protected-store.com/item",
        status_code=403,
        html_content=(
            "<html><body>"
            "<h1>Access Denied - Cloudflare Ray ID</h1>"
            "</body></html>"
        ),
        content_type="text/html",
        redirect_count=0,
        is_blocked_or_challenge=True,
    )

    with patch(
        "backend.app.api.routes.validate_and_resolve_url",
        return_value=(
            "https://protected-store.com/item",
            ["104.16.1.1"],
        ),
    ):
        with patch(
            "backend.app.api.routes.safe_fetch_page",
            return_value=mock_blocked,
        ):
            response = client.post(
                "/api/analyze",
                json={
                    "url": "https://protected-store.com/item"
                },
            )

    assert response.status_code == 200

    data = response.json()

    assert data["analysis_status"] == "BLOCKED"
    assert data["error_code"] == "ACCESS_RESTRICTED"
    assert data["has_sufficient_evidence"] is False
    assert data["risk_score"] is None