import json
from pathlib import Path

from app.schemas.common import ConfidenceLevel, NormalizedEvidence, RiskLevel, SourceType
from app.services.verification import evaluate_verification


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "sample_evidence.json"


def test_high_risk_detection_and_no_double_counting():
    data = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    case = data["suspicious_case"]

    evidence = [
        NormalizedEvidence(
            title="Job Scam Alert - GlobalTech Internships",
            url="https://scamwatch.example.org/globaltech-internships",
            domain="scamwatch.example.org",
            source_type=SourceType.SCAM_REPORT,
            extracted_content="Multiple students reported a recruitment scam asking for registration fee and training fee.",
            evidence_summary="Students reported registration fee scam.",
            reliability=0.8,
        ),
        NormalizedEvidence(
            title="Deep Research Synthesis",
            url="https://research.example.org/report",
            domain="research.example.org",
            source_type=SourceType.DEEP_RESEARCH,
            extracted_content="Registration fee and Telegram interview are recurring complaints.",
            evidence_summary="Recurring complaints about registration fee.",
            reliability=0.8,
        ),
    ]

    report = evaluate_verification(
        job_id="job_test_01",
        session_id="sess_test_01",
        job_url=case["job_url"],
        job_description=case["job_description"],
        evidence_items=evidence,
        recruiter_email=case["recruiter_email"],
    )

    assert report.risk_score >= 76
    assert report.risk_level == RiskLevel.VERY_HIGH
    indicator_ids = [f.indicator_id for f in report.findings]
    # Ensure no duplicate indicator IDs even though multiple sources mention registration fee
    assert len(indicator_ids) == len(set(indicator_ids))
    assert "upfront_registration_fee" in indicator_ids
    assert "training_onboarding_fee" in indicator_ids
    assert "suspicious_recruiter_email" in indicator_ids
    assert "suspicious_interview_process" in indicator_ids
    assert "sensitive_document_request" in indicator_ids


def test_legitimate_offer_low_risk():
    data = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    case = data["legitimate_case"]

    evidence = [
        NormalizedEvidence(
            title="Acme Cloud Official Website",
            url="https://acme-cloud.example.com",
            domain="acme-cloud.example.com",
            source_type=SourceType.COMPANY_WEBSITE,
            extracted_content="Acme Cloud Inc. builds developer infrastructure.",
            evidence_summary="Official company site.",
            reliability=0.9,
        ),
        NormalizedEvidence(
            title="Acme Cloud Careers - Backend Engineering Intern",
            url="https://careers.acme-cloud.example.com/jobs/123",
            domain="careers.acme-cloud.example.com",
            source_type=SourceType.CAREERS_PAGE,
            extracted_content="Backend Engineering Intern role open on official careers page.",
            evidence_summary="Official careers listing.",
            reliability=0.9,
        ),
        NormalizedEvidence(
            title="Acme Cloud News",
            url="https://news.example.com/acme-cloud",
            domain="news.example.com",
            source_type=SourceType.WEB_SEARCH,
            extracted_content="Acme Cloud Inc. announces new engineering cohort.",
            evidence_summary="News coverage.",
            reliability=0.75,
        ),
        NormalizedEvidence(
            title="Deep Research - Acme Cloud",
            url="https://docs.acme-cloud.example.com",
            domain="docs.acme-cloud.example.com",
            source_type=SourceType.DEEP_RESEARCH,
            extracted_content="Acme Cloud Inc. has consistent corporate records.",
            evidence_summary="Consistent corporate records.",
            reliability=0.85,
        ),
    ]

    report = evaluate_verification(
        job_id="job_test_02",
        session_id="sess_test_02",
        job_url=case["job_url"],
        job_description=case["job_description"],
        evidence_items=evidence,
        company_hint="Acme Cloud Inc.",
        title_hint="Backend Engineering Intern",
        recruiter_email=case["recruiter_email"],
    )

    assert report.risk_score <= 25
    assert report.risk_level == RiskLevel.LOW
    assert report.confidence == ConfidenceLevel.HIGH
    assert len(report.findings) == 0
    assert len(report.positive_indicators) >= 4


def test_insufficient_evidence_does_not_classify_as_high_risk():
    report = evaluate_verification(
        job_id="job_test_03",
        session_id=None,
        job_url="https://obscure-startup.example.com/job",
        job_description="Software Developer role at Obscure Startup.",
        evidence_items=[],
    )

    assert report.confidence == ConfidenceLevel.LOW
    assert report.risk_score <= 50
    assert report.risk_level in (RiskLevel.LOW, RiskLevel.MODERATE)
    assert len(report.inconclusive_notes) > 0
