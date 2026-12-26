import logging
from typing import Optional

from app.config import get_settings
from app.schemas.common import NormalizedEvidence, SourceType
from app.services.you_common import post_with_retries
from app.utils.security import (
    UnsafeURLError,
    extract_domain,
    sanitize_untrusted_text,
    validate_public_http_url,
)

logger = logging.getLogger(__name__)


async def extract_url_evidence(
    target_url: str,
    source_type: SourceType = SourceType.JOB_LISTING,
) -> Optional[NormalizedEvidence]:
    """Call You.com Extract API (POST /v1/extract) and normalize page content."""
    try:
        validated_url = validate_public_http_url(target_url)
    except UnsafeURLError as exc:
        logger.warning("Blocked unsafe URL for extraction (%s): %s", target_url, exc)
        raise

    settings = get_settings()
    payload = {
        "url": validated_url,
        "full_page": {"extraction_formats": ["markdown"]},
        "extraction_source": "blend",
        "timeout": min(int(settings.you_api_timeout_seconds), 90),
    }

    data = await post_with_retries(
        url=settings.you_extract_url,
        payload=payload,
        timeout_seconds=settings.you_api_timeout_seconds,
    )

    contents = data.get("contents", {}) or {}
    full_page = contents.get("full_page", {}) or {}
    markdown_text = full_page.get("markdown") or full_page.get("html") or ""
    cleaned_content = sanitize_untrusted_text(markdown_text, max_chars=12000)

    title = sanitize_untrusted_text(data.get("title") or validated_url, max_chars=300)
    summary = sanitize_untrusted_text(cleaned_content[:500], max_chars=500) if cleaned_content else "Page extracted with minimal text."

    reliability = 0.85 if source_type in (SourceType.COMPANY_WEBSITE, SourceType.CAREERS_PAGE) else 0.75

    return NormalizedEvidence(
        title=title,
        url=data.get("url") or validated_url,
        domain=extract_domain(validated_url),
        source_type=source_type,
        extracted_content=cleaned_content,
        evidence_summary=summary,
        reliability=reliability,
        raw_provider="you.com/extract",
    )
