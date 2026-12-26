from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, model_validator

from app.schemas.common import JobStatus, utc_now


class JobAnalyzeRequest(BaseModel):
    job_url: Optional[str] = Field(default=None, max_length=2048)
    job_description: Optional[str] = Field(default=None, max_length=30000)
    company_name: Optional[str] = Field(default=None, max_length=200)
    job_title: Optional[str] = Field(default=None, max_length=200)
    recruiter_email: Optional[str] = Field(default=None, max_length=254)
    session_id: Optional[str] = Field(default=None, max_length=64)

    @model_validator(mode="after")
    def validate_at_least_one_input(self) -> "JobAnalyzeRequest":
        if not (self.job_url and self.job_url.strip()) and not (
            self.job_description and self.job_description.strip()
        ):
            raise ValueError("Provide at least a job_url or a job_description.")
        return self


class JobAnalyzeResponse(BaseModel):
    job_id: str
    report_id: Optional[str] = None
    session_id: Optional[str] = None
    status: JobStatus
    progress: int = Field(default=0, ge=0, le=100)
    message: str = "Investigation queued."


class JobStatusResponse(BaseModel):
    job_id: str
    session_id: Optional[str] = None
    status: JobStatus
    progress: int = Field(default=0, ge=0, le=100)
    current_step: str = "Queued"
    steps_completed: list[str] = Field(default_factory=list)
    report_id: Optional[str] = None
    error: Optional[str] = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
