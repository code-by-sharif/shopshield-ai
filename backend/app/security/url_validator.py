import socket
import ipaddress
from urllib.parse import urlparse
from typing import Tuple, List
from backend.app.config import settings

class SecurityValidationError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message

# Additional non-routable / cloud metadata IPs
BLOCKED_SPECIFIC_IPS = {
    "169.254.169.254", # AWS, GCP, Azure, OpenStack instance metadata
    "100.100.100.200", # Alibaba Cloud metadata
}

BLOCKED_HOSTNAME_SUFFIXES = (
    ".localhost",
    ".local",
    ".internal",
    ".lan",
    ".home",
    ".corp",
    ".intra",
    ".arpa",
)

BLOCKED_HOSTNAMES = {
    "localhost",
    "metadata.google.internal",
    "metadata",
    "instance-data",
}

ALLOWED_PORTS = {80, 443}

def is_ip_blocked(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> Tuple[bool, str]:
    """
    Checks if an IP address belongs to any non-public or dangerous IP range.
    """
    ip_str = str(ip)
    if ip_str in BLOCKED_SPECIFIC_IPS:
        return True, f"Destination IP {ip_str} is a protected cloud metadata address."
    
    if ip.is_loopback:
        return True, f"Destination IP {ip_str} is a loopback address."
    
    if ip.is_private:
        return True, f"Destination IP {ip_str} is in a private RFC1918 / RFC4193 range."
        
    if ip.is_link_local:
        return True, f"Destination IP {ip_str} is a link-local address."
        
    if ip.is_multicast:
        return True, f"Destination IP {ip_str} is a multicast address."
        
    if ip.is_reserved:
        return True, f"Destination IP {ip_str} is a reserved IP address."
        
    if ip.is_unspecified:
        return True, f"Destination IP {ip_str} is an unspecified address (0.0.0.0 or ::)."

    # CGNAT range check (100.64.0.0/10)
    if isinstance(ip, ipaddress.IPv4Address):
        cgnat_net = ipaddress.IPv4Network("100.64.0.0/10")
        if ip in cgnat_net:
            return True, f"Destination IP {ip_str} is in the shared CGNAT address space."

    return False, ""

def validate_and_resolve_url(raw_url: str) -> Tuple[str, List[str]]:
    """
    Validates a user-submitted URL against SSRF and network misuse rules.
    Resolves DNS and verifies all target IP addresses.
    Returns the parsed sanitized URL and a list of resolved public IP addresses.
    """
    if not raw_url or not isinstance(raw_url, str):
        raise SecurityValidationError("INVALID_URL", "The provided URL is empty or invalid.")

    stripped_url = raw_url.strip()
    if len(stripped_url) > 2048:
        raise SecurityValidationError("URL_TOO_LONG", "The provided URL exceeds the maximum allowed length of 2048 characters.")

    try:
        parsed = urlparse(stripped_url)
    except Exception as e:
        raise SecurityValidationError("MALFORMED_URL", f"Unable to parse URL: {str(e)}")

    # Scheme verification
    scheme = parsed.scheme.lower()
    if not scheme:
        raise SecurityValidationError("MISSING_SCHEME", "URL must begin with http:// or https://")
    if scheme not in settings.ALLOWED_SCHEMES:
        raise SecurityValidationError(
            "UNSUPPORTED_SCHEME",
            f"Scheme '{scheme}' is forbidden. Only HTTP and HTTPS are permitted."
        )

    # Hostname verification
    hostname = parsed.hostname
    if not hostname:
        raise SecurityValidationError("MISSING_HOST", "URL does not contain a valid hostname.")

    hostname_lower = hostname.lower()

    if hostname_lower in BLOCKED_HOSTNAMES or any(hostname_lower.endswith(sfx) for sfx in BLOCKED_HOSTNAME_SUFFIXES):
        raise SecurityValidationError(
            "FORBIDDEN_HOST",
            f"Target host '{hostname}' refers to a local, internal, or cloud metadata name."
        )

    # Port verification
    if parsed.port is not None and parsed.port not in ALLOWED_PORTS:
        raise SecurityValidationError(
            "UNSUPPORTED_PORT",
            f"Port {parsed.port} is not permitted. Only standard web ports (80, 443) are allowed."
        )

    # Check if hostname itself is directly written as an IP address
    try:
        direct_ip = ipaddress.ip_address(hostname_lower)
        blocked, reason = is_ip_blocked(direct_ip)
        if blocked:
            raise SecurityValidationError("SSRF_BLOCKED_IP", reason)
        return stripped_url, [str(direct_ip)]
    except ValueError:
        # Not a raw IP literal; proceed to DNS resolution
        pass

    # DNS Resolution
    try:
        addr_info = socket.getaddrinfo(hostname, parsed.port or (443 if scheme == "https" else 80), socket.AF_UNSPEC, socket.SOCK_STREAM)
    except socket.gaierror as e:
        raise SecurityValidationError("DNS_RESOLUTION_FAILED", f"Could not resolve domain name '{hostname}': {str(e)}")
    except Exception as e:
        raise SecurityValidationError("DNS_LOOKUP_ERROR", f"Error resolving domain '{hostname}': {str(e)}")

    if not addr_info:
        raise SecurityValidationError("NO_DNS_RECORDS", f"Domain '{hostname}' did not resolve to any IP addresses.")

    resolved_ips: List[str] = []
    for entry in addr_info:
        sockaddr = entry[4]
        ip_str = sockaddr[0]
        try:
            ip_obj = ipaddress.ip_address(ip_str)
            blocked, reason = is_ip_blocked(ip_obj)
            if blocked:
                raise SecurityValidationError(
                    "SSRF_BLOCKED_IP",
                    f"Domain '{hostname}' resolved to blocked IP '{ip_str}': {reason}"
                )
            if ip_str not in resolved_ips:
                resolved_ips.append(ip_str)
        except ValueError:
            raise SecurityValidationError("INVALID_IP_RESOLVED", f"Resolved invalid IP address format: {ip_str}")

    return stripped_url, resolved_ips
