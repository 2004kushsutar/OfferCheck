import logging
from typing import List

from app.config import get_settings
from app.schemas.common import NormalizedEvidence, SourceType
from app.services.you_common import post_with_retries
from app.utils.security import extract_domain, sanitize_untrusted_text

logger = logging.getLogger(__name__)


def _classify_search_source(url: str, title: str, snippet: str, query_hint: str) -> tuple[SourceType, float]:
    combined = f"{title} {snippet} {url}".lower()
    if any(w in combined for w in ("scam", "fraud", "complaint", "fake", "ripoff", "warning", "reddit.com")):
        return SourceType.SCAM_REPORT, 0.72
    if "careers" in url.lower() or "jobs." in url.lower():
        return SourceType.CAREERS_PAGE, 0.85
    if query_hint == "company":
        return SourceType.COMPANY_WEBSITE, 0.75
    return SourceType.WEB_SEARCH, 0.65


async def search_web_evidence(
    query: str,
    count: int = 6,
    query_hint: str = "general",
) -> List[NormalizedEvidence]:
    """Call You.com Web Search API (POST /v1/search) and normalize results."""
    settings = get_settings()
    payload = {
        "query": query,
        "count": max(1, min(count, 20)),
    }
    data = await post_with_retries(
        url=settings.you_search_url,
        payload=payload,
        timeout_seconds=settings.you_api_timeout_seconds,
    )

    results = data.get("results", {})
    web_items = results.get("web", []) or []
    news_items = results.get("news", []) or []

    evidence_list: List[NormalizedEvidence] = []
    for item in web_items + news_items:
        item_url = (item.get("url") or "").strip()
        if not item_url:
            continue
        title = sanitize_untrusted_text(item.get("title") or item_url, max_chars=300)
        snippets = item.get("snippets") or []
        raw_snippet = item.get("snippet") or item.get("description") or ""
        if snippets and isinstance(snippets, list):
            combined_text = "\n".join(str(s) for s in snippets if s)
        else:
            combined_text = str(raw_snippet)

        cleaned_content = sanitize_untrusted_text(combined_text, max_chars=4000)
        summary = sanitize_untrusted_text(str(raw_snippet) or cleaned_content, max_chars=400)
        source_type, reliability = _classify_search_source(item_url, title, summary, query_hint)

        evidence_list.append(
            NormalizedEvidence(
                title=title,
                url=item_url,
                domain=extract_domain(item_url),
                source_type=source_type,
                extracted_content=cleaned_content,
                evidence_summary=summary,
                reliability=reliability,
                raw_provider="you.com/search",
            )
        )

    return evidence_list
