from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field

from app.schemas.common import JobStatus, utc_now


class ChatSessionCreateResponse(BaseModel):
    session_id: str
    title: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class ChatMessageSchema(BaseModel):
    message_id: str
    session_id: str
    role: Literal["user", "assistant", "system"]
    content: str
    report_id: Optional[str] = None
    job_id: Optional[str] = None
    created_at: datetime = Field(default_factory=utc_now)


class ChatSessionDetailResponse(BaseModel):
    session_id: str
    title: str
    active_report_id: Optional[str] = None
    active_job_id: Optional[str] = None
    messages: List[ChatMessageSchema] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ChatMessageCreateRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=30000)
    job_url: Optional[str] = Field(default=None, max_length=2048)
    job_description: Optional[str] = Field(default=None, max_length=30000)


class ChatMessageCreateResponse(BaseModel):
    user_message: ChatMessageSchema
    assistant_message: ChatMessageSchema
    job_id: Optional[str] = None
    report_id: Optional[str] = None
    investigation_status: Optional[JobStatus] = None
    session_title: str
