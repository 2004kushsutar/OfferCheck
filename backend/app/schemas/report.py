from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

from app.schemas.common import ConfidenceLevel, RiskLevel, SourceType, utc_now


class FindingItem(BaseModel):
    indicator_id: str
    title: str
    severity: str  # low, medium, high, critical
    weight: int
    description: str
    evidence_excerpt: Optional[str] = None
    source_urls: List[str] = Field(default_factory=list)


class PositiveIndicatorItem(BaseModel):
    indicator_id: str
    title: str
    weight: int
    description: str
    source_urls: List[str] = Field(default_factory=list)


class EvidenceSourceResponse(BaseModel):
    source_id: str
    report_id: str
    title: str
    url: str
    domain: str
    source_type: SourceType
    extracted_content: str = ""
    evidence_summary: str = ""
    reliability: float = 0.6
    retrieved_at: datetime = Field(default_factory=utc_now)


class VerificationReportResponse(BaseModel):
    report_id: str
    job_id: str
    session_id: Optional[str] = None
    company: str
    job_title: str
    job_url: Optional[str] = None
    risk_score: int = Field(ge=0, le=100)
    risk_level: RiskLevel
    confidence: ConfidenceLevel
    evidence_coverage: int = Field(ge=0, le=100, description="Percentage of verification checks with usable evidence")
    summary: str
    score_explanation: str
    findings: List[FindingItem] = Field(default_factory=list)
    positive_indicators: List[PositiveIndicatorItem] = Field(default_factory=list)
    inconclusive_notes: List[str] = Field(default_factory=list)
    recommendation: str
    sources: List[EvidenceSourceResponse] = Field(default_factory=list)
    api_warnings: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=utc_now)


class HistoryItem(BaseModel):
    session_id: str
    title: str
    last_message_preview: Optional[str] = None
    latest_report_id: Optional[str] = None
    company: Optional[str] = None
    job_title: Optional[str] = None
    risk_score: Optional[int] = None
    risk_level: Optional[RiskLevel] = None
    created_at: datetime
    updated_at: datetime


class HistoryListResponse(BaseModel):
    items: List[HistoryItem]
    total: int
    limit: int
    offset: int
