from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.schemas.chat import ChatMessageCreateRequest
from app.schemas.common import ConfidenceLevel, NormalizedEvidence, RiskLevel, SourceType
from app.schemas.report import FindingItem, VerificationReportResponse
from app.services.chat_service import handle_user_message
from app.services.response_generator import (
    LLMConfigurationError,
    generate_conversational_reply,
    generate_investigation_summary,
    needs_fresh_research,
)


class InMemoryChatRepo:
    def __init__(self, session_doc, messages=None):
        self.session_doc = dict(session_doc)
        self.messages = list(messages or [])

    async def get_session(self, session_id):
        return self.session_doc if self.session_doc["session_id"] == session_id else None

    async def add_message(self, msg):
        self.messages.append(dict(msg))
        return msg

    async def get_messages(self, session_id, limit=100):
        return [m for m in self.messages if m["session_id"] == session_id][-limit:]

    async def update_session(self, session_id, updates):
        self.session_doc.update(updates)


class InMemoryJobRepo:
    def __init__(self):
        self.jobs = {}

    async def create_job(self, doc):
        self.jobs[doc["job_id"]] = doc
        return doc


class InMemoryReportRepo:
    def __init__(self, report_doc=None, sources=None):
        self.report_doc = report_doc
        self.sources = sources or []

    async def get_report(self, report_id):
        if self.report_doc and self.report_doc["report_id"] == report_id:
            return self.report_doc
        return None

    async def get_sources_for_report(self, report_id):
        return self.sources


def _sample_report_dict():
    return {
        "report_id": "rep_test47",
        "job_id": "job_test47",
        "session_id": "sess_test47",
        "company": "Apex Digital Labs",
        "job_title": "Software Intern",
        "job_url": "https://apex-digital.example.com/intern",
        "risk_score": 47,
        "risk_level": "Moderate Risk",
        "confidence": "Medium",
        "evidence_coverage": 60,
        "score_explanation": "Score 47/100 calculated from baseline 25 + 32 warning - 10 positive.",
        "recommendation": "Verify corporate registration and recruiter domain before proceeding.",
        "findings": [
            {
                "indicator_id": "suspicious_recruiter_email",
                "title": "Free or Unofficial Recruiter Contact Domain",
                "severity": "high",
                "weight": 14,
                "description": "Uses gmail.com instead of corporate domain.",
                "evidence_excerpt": "hr.apex@gmail.com",
                "source_urls": ["https://apex-digital.example.com/intern"],
            }
        ],
        "positive_indicators": [
            {
                "indicator_id": "official_website_exists",
                "title": "Official Company Presence Found",
                "weight": 10,
                "description": "Website found.",
                "source_urls": ["https://apex-digital.example.com"],
            }
        ],
        "inconclusive_notes": [],
        "api_warnings": [],
    }


def _make_mock_genai_client(reply_text: str):
    mock_generate = AsyncMock(return_value=SimpleNamespace(text=reply_text))
    mock_client = MagicMock()
    mock_client.aio.models.generate_content = mock_generate
    return mock_client, mock_generate


def test_needs_fresh_research_routing():
    report = _sample_report_dict()
    assert needs_fresh_research("Why is the risk score 47?", report) is False
    assert needs_fresh_research("Should I attend the interview?", report) is False
    assert needs_fresh_research("Is this company registered in India?", report) is True
    assert needs_fresh_research("Who is the founder?", None) is True


@pytest.mark.asyncio
async def test_missing_gemini_key_raises_configuration_error(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    from app.config import get_settings

    get_settings.cache_clear()
    with pytest.raises(LLMConfigurationError):
        await generate_conversational_reply("Why is the risk score 47?", report=_sample_report_dict())
    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_generate_investigation_summary_uses_report_context(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "AIza_test_key_123456")
    from app.config import get_settings

    get_settings.cache_clear()

    report = VerificationReportResponse(
        report_id="rep_1",
        job_id="job_1",
        session_id="sess_1",
        company="Apex Digital Labs",
        job_title="Software Intern",
        risk_score=47,
        risk_level=RiskLevel.MODERATE,
        confidence=ConfidenceLevel.MEDIUM,
        evidence_coverage=60,
        summary="Moderate Risk (47/100)",
        score_explanation="Baseline 25 + 22",
        findings=[
            FindingItem(
                indicator_id="suspicious_recruiter_email",
                title="Free Recruiter Domain",
                severity="high",
                weight=14,
                description="Uses gmail.com",
            )
        ],
        recommendation="Verify recruiter domain.",
        sources=[],
    )

    mock_client, mock_generate = _make_mock_genai_client(
        "Apex Digital Labs scored 47/100 (Moderate Risk)."
    )

    with patch("app.services.response_generator.genai.Client", return_value=mock_client):
        text = await generate_investigation_summary(report)

    assert "47/100" in text
    config = mock_generate.call_args.kwargs["config"]
    assert "Apex Digital Labs" in config.system_instruction
    assert '"risk_score": 47' in config.system_instruction
    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_followup_triggers_you_search_and_persists_messages(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "AIza_test_key_123456")
    from app.config import get_settings

    get_settings.cache_clear()

    now = datetime.now(timezone.utc)
    session_doc = {
        "session_id": "sess_test47",
        "title": "Apex Digital Labs — Software Intern",
        "active_report_id": "rep_test47",
        "created_at": now,
        "updated_at": now,
    }
    chat_repo = InMemoryChatRepo(session_doc)
    job_repo = InMemoryJobRepo()
    report_repo = InMemoryReportRepo(report_doc=_sample_report_dict(), sources=[])

    fresh_ev = [
        NormalizedEvidence(
            title="MCA Company Registry - Apex Digital Labs",
            url="https://registry.example.in/apex",
            domain="registry.example.in",
            source_type=SourceType.WEB_SEARCH,
            extracted_content="Apex Digital Labs Private Limited is registered in Bengaluru, India.",
            evidence_summary="Registered in Bengaluru, India.",
        )
    ]

    mock_client, _ = _make_mock_genai_client(
        "According to the fresh search results, Apex Digital Labs Private Limited is registered in Bengaluru, India, while the report risk score remains 47/100."
    )

    with (
        patch("app.services.chat_service.search_web_evidence", new=AsyncMock(return_value=fresh_ev)) as mock_search,
        patch("app.services.response_generator.genai.Client", return_value=mock_client),
    ):
        res = await handle_user_message(
            session_id="sess_test47",
            payload=ChatMessageCreateRequest(content="Is this company registered in India?"),
            chat_repo=chat_repo,
            job_repo=job_repo,
            report_repo=report_repo,
        )

    mock_search.assert_awaited_once()
    assert "Bengaluru, India" in res.assistant_message.content
    assert len(chat_repo.messages) == 2
    assert res.report_id == "rep_test47"
    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_gemini_failure_returns_explicit_error_message(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    from app.config import get_settings

    get_settings.cache_clear()

    now = datetime.now(timezone.utc)
    chat_repo = InMemoryChatRepo(
        {"session_id": "sess_err", "title": "Test", "active_report_id": "rep_test47", "created_at": now, "updated_at": now}
    )
    res = await handle_user_message(
        session_id="sess_err",
        payload=ChatMessageCreateRequest(content="Why is the risk score 47?"),
        chat_repo=chat_repo,
        job_repo=InMemoryJobRepo(),
        report_repo=InMemoryReportRepo(report_doc=_sample_report_dict()),
    )

    assert "GEMINI_API_KEY" in res.assistant_message.content
    assert len(chat_repo.messages) == 2
    get_settings.cache_clear()
