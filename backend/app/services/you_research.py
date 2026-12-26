import logging
from dataclasses import dataclass
from typing import List

from app.config import get_settings
from app.schemas.common import NormalizedEvidence, SourceType
from app.services.you_common import post_with_retries
from app.utils.security import extract_domain, sanitize_untrusted_text

logger = logging.getLogger(__name__)


@dataclass
class ResearchResult:
    synthesized_markdown: str
    evidence_items: List[NormalizedEvidence]


async def run_deep_research(
    query_prompt: str,
    research_effort: str = "standard",
) -> ResearchResult:
    """Call You.com Research API (POST /v1/research) and normalize synthesized output and sources."""
    settings = get_settings()
    payload = {
        "input": query_prompt[:39000],
        "research_effort": research_effort,
    }

    data = await post_with_retries(
        url=settings.you_research_url,
        payload=payload,
        timeout_seconds=settings.you_research_timeout_seconds,
        max_retries=1,
    )

    output = data.get("output", {}) or {}
    content = sanitize_untrusted_text(str(output.get("content") or ""), max_chars=15000)
    raw_sources = output.get("sources") or []

    evidence_items: List[NormalizedEvidence] = []
    for src in raw_sources:
        src_url = (src.get("url") or "").strip()
        if not src_url:
            continue
        title = sanitize_untrusted_text(src.get("title") or src_url, max_chars=300)
        snippets = src.get("snippets") or []
        joined_snippets = "\n".join(str(s) for s in snippets if s)
        cleaned = sanitize_untrusted_text(joined_snippets, max_chars=4000)
        summary = sanitize_untrusted_text(cleaned[:400], max_chars=400)

        evidence_items.append(
            NormalizedEvidence(
                title=title,
                url=src_url,
                domain=extract_domain(src_url),
                source_type=SourceType.DEEP_RESEARCH,
                extracted_content=cleaned,
                evidence_summary=summary or "Cited by You.com Research API.",
                reliability=0.80,
                raw_provider="you.com/research",
            )
        )

    return ResearchResult(
        synthesized_markdown=content,
        evidence_items=evidence_items,
    )
