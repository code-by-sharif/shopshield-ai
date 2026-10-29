import pytest
from backend.app.security.url_validator import (
    validate_and_resolve_url,
    SecurityValidationError,
)

def test_reject_empty_and_malformed_urls():
    with pytest.raises(SecurityValidationError) as exc:
        validate_and_resolve_url("")
    assert exc.value.code == "INVALID_URL"

    with pytest.raises(SecurityValidationError) as exc:
        validate_and_resolve_url("htp:/not-a-valid-scheme")
    assert exc.value.code in ("UNSUPPORTED_SCHEME", "MISSING_HOST")

def test_reject_unsupported_schemes():
    forbidden = [
        "file:///etc/passwd",
        "ftp://files.example.com",
        "gopher://example.com",
        "javascript:alert(1)",
        "data:text/html,<h1>test</h1>"
    ]
    for url in forbidden:
        with pytest.raises(SecurityValidationError) as exc:
            validate_and_resolve_url(url)
        assert exc.value.code == "UNSUPPORTED_SCHEME"

def test_reject_localhost_and_internal_hostnames():
    blocked_hosts = [
        "http://localhost/admin",
        "https://localhost:443/test",
        "http://sub.localhost/item",
        "http://server.local/page",
        "http://metadata.google.internal/computeMetadata/v1/",
    ]
    for url in blocked_hosts:
        with pytest.raises(SecurityValidationError) as exc:
            validate_and_resolve_url(url)
        assert exc.value.code in ("FORBIDDEN_HOST", "SSRF_BLOCKED_IP")

def test_reject_private_and_loopback_ips():
    private_ips = [
        "http://127.0.0.1/status",
        "http://127.0.0.2:80/",
        "http://10.0.0.1/secret",
        "http://192.168.1.1/router",
        "http://172.16.5.4/dashboard",
        "http://0.0.0.0:80/",
    ]
    for url in private_ips:
        with pytest.raises(SecurityValidationError) as exc:
            validate_and_resolve_url(url)
        assert exc.value.code == "SSRF_BLOCKED_IP"

def test_reject_cloud_metadata_ip():
    metadata_url = "http://169.254.169.254/latest/meta-data/"
    with pytest.raises(SecurityValidationError) as exc:
        validate_and_resolve_url(metadata_url)
    assert exc.value.code == "SSRF_BLOCKED_IP"

def test_reject_forbidden_ports():
    invalid_ports = [
        "http://example.com:22/ssh",
        "http://example.com:25/mail",
        "http://example.com:3306/db",
        "http://example.com:8080/alt",
    ]
    for url in invalid_ports:
        with pytest.raises(SecurityValidationError) as exc:
            validate_and_resolve_url(url)
        assert exc.value.code == "UNSUPPORTED_PORT"
