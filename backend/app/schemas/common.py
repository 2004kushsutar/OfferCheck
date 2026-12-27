from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class RiskLevel(str, Enum):
    LOW = "Low Risk"
    MODERATE = "Moderate Risk"
    HIGH = "High Risk"
    VERY_HIGH = "Very High Risk"


class ConfidenceLevel(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class SourceType(str, Enum):
    JOB_LISTING = "job_listing"
    COMPANY_WEBSITE = "company_website"
    CAREERS_PAGE = "careers_page"
    WEB_SEARCH = "web_search"
    DEEP_RESEARCH = "deep_research"
    SCAM_REPORT = "scam_report"


class APIInfoResponse(BaseModel):
    name: str
    version: str
    status: str = "operational"
    docs_url: str = "/docs"
    endpoints: dict


class HealthResponse(BaseModel):
    status: str
    database: str
    database_connected: bool
    you_api_configured: bool
    groq_api_configured: bool = False
    gemini_api_configured: bool = False
    timestamp: datetime = Field(default_factory=utc_now)


class NormalizedEvidence(BaseModel):
    """Unified evidence item produced by You.com Search, Extract, and Research services."""

    title: str
    url: str
    domain: str
    source_type: SourceType
    extracted_content: str = ""
    evidence_summary: str = ""
    reliability: float = Field(default=0.6, ge=0.0, le=1.0)
    retrieved_at: datetime = Field(default_factory=utc_now)
    raw_provider: str = "you.com"
    error: Optional[str] = None
