import pytest

from app.utils.security import (
    UnsafeURLError,
    extract_first_url,
    sanitize_untrusted_text,
    validate_public_http_url,
)


def test_validate_public_http_url_accepts_https():
    assert validate_public_http_url("https://example.com/jobs/1") == "https://example.com/jobs/1"


@pytest.mark.parametrize(
    "bad_url",
    [
        "http://localhost:8000/admin",
        "http://127.0.0.1/secret",
        "http://169.254.169.254/latest/meta-data",
        "http://10.0.0.5/internal",
        "http://192.168.1.1/router",
        "file:///etc/passwd",
        "ftp://example.com/file",
        "https://user:pass@example.com/job",
    ],
)
def test_validate_public_http_url_blocks_ssrf(bad_url):
    with pytest.raises(UnsafeURLError):
        validate_public_http_url(bad_url)


def test_extract_first_url():
    text = "Check this offer: https://careers.example.com/intern?id=42, thanks!"
    assert extract_first_url(text) == "https://careers.example.com/intern?id=42"


def test_sanitize_untrusted_text():
    dirty = "Hello\x00World\x07!"
    assert sanitize_untrusted_text(dirty) == "Hello World !"
