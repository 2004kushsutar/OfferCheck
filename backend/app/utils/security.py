import ipaddress
import re
import socket
from urllib.parse import urlparse


URL_REGEX = re.compile(r"https?://[^\s<>\"'\)\]]+", re.IGNORECASE)

BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "ip6-localhost",
    "ip6-loopback",
    "metadata.google.internal",
    "169.254.169.254",
}


class UnsafeURLError(ValueError):
    """Raised when a URL fails validation or SSRF protection checks."""


def validate_public_http_url(raw_url: str) -> str:
    """Validate that a URL is a public http/https URL and not an internal/SSRF target."""
    if not raw_url or not isinstance(raw_url, str):
        raise UnsafeURLError("URL must be a non-empty string.")

    cleaned = raw_url.strip().rstrip(".,;)")
    if len(cleaned) > 2048:
        raise UnsafeURLError("URL exceeds maximum allowed length (2048 characters).")

    parsed = urlparse(cleaned)
    if parsed.scheme.lower() not in {"http", "https"}:
        raise UnsafeURLError("Only http and https URLs are supported.")

    if not parsed.netloc or not parsed.hostname:
        raise UnsafeURLError("URL must contain a valid hostname.")

    if parsed.username or parsed.password:
        raise UnsafeURLError("URLs with embedded credentials are not allowed.")

    hostname = parsed.hostname.lower().strip(".")
    if hostname in BLOCKED_HOSTNAMES or hostname.endswith(".local") or hostname.endswith(".internal"):
        raise UnsafeURLError("Internal or reserved hostnames are not permitted.")

    # Check if hostname is an IP literal
    try:
        ip_obj = ipaddress.ip_address(hostname)
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_reserved
            or ip_obj.is_unspecified
        ):
            raise UnsafeURLError("Private, loopback, or reserved IP addresses are not permitted.")
    except ValueError:
        # Not an IP literal; resolve DNS if possible without failing on offline/restricted env
        try:
            addr_info = socket.getaddrinfo(hostname, None)
            for info in addr_info:
                resolved_ip = info[4][0]
                ip_obj = ipaddress.ip_address(resolved_ip)
                if (
                    ip_obj.is_private
                    or ip_obj.is_loopback
                    or ip_obj.is_link_local
                    or ip_obj.is_multicast
                    or ip_obj.is_reserved
                    or ip_obj.is_unspecified
                ):
                    raise UnsafeURLError("Target domain resolves to a private or reserved IP address.")
        except socket.gaierror:
            # Allow You.com Extract/Search to handle unresolved/external DNS if offline locally
            pass

    return cleaned


def extract_domain(url: str) -> str:
    try:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
        return host[4:] if host.startswith("www.") else host
    except Exception:
        return ""


def extract_first_url(text: str) -> str | None:
    if not text:
        return None
    match = URL_REGEX.search(text)
    return match.group(0).rstrip(".,;)") if match else None


def sanitize_untrusted_text(text: str, max_chars: int = 12000) -> str:
    """Strip control characters and truncate untrusted external webpage content."""
    if not text:
        return ""
    # Remove null bytes and non-printable control chars except newlines/tabs
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", text)
    if len(cleaned) > max_chars:
        cleaned = cleaned[:max_chars] + "\n...[truncated]"
    return cleaned.strip()


def mask_secret(value: str) -> str:
    if not value or len(value) < 8:
        return "***"
    return f"{value[:4]}...{value[-4:]}"
