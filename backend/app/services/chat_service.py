import logging
import re
import uuid
from typing import List, Optional

from app.database.repositories.chat_repo import ChatRepository
from app.database.repositories.job_repo import JobRepository
from app.database.repositories.report_repo import ReportRepository
from app.schemas.chat import ChatMessageCreateRequest, ChatMessageCreateResponse, ChatMessageSchema
from app.schemas.common import JobStatus, NormalizedEvidence, utc_now
from app.services.investigation_runner import schedule_investigation_job
from app.services.response_generator import (
    LLMServiceError,
    generate_conversational_reply,
    needs_fresh_research,
)
from app.services.you_common import YouAPIError
from app.services.you_search import search_web_evidence
from app.utils.security import UnsafeURLError, extract_first_url, validate_public_http_url

logger = logging.getLogger(__name__)


def _looks_like_job_description(text: str) -> bool:
    if len(text) >= 280:
        return True
    job_markers = (
        "responsibilities",
        "qualifications",
        "stipend",
        "salary",
        "apply now",
        "registration fee",
        "training fee",
        "security deposit",
        "job description",
        "role:",
        "company:",
    )
    lower = text.lower()
    return sum(1 for m in job_markers if m in lower) >= 2


async def handle_user_message(
    session_id: str,
    payload: ChatMessageCreateRequest,
    chat_repo: ChatRepository,
    job_repo: JobRepository,
    report_repo: ReportRepository,
) -> ChatMessageCreateResponse:
    """Process a user chat message: start an investigation or generate a contextual Groq response."""
    session = await chat_repo.get_session(session_id)
    if not session:
        raise KeyError(f"Chat session '{session_id}' not found.")

    user_msg_doc = {
        "message_id": f"msg_{uuid.uuid4().hex[:12]}",
        "session_id": session_id,
        "role": "user",
        "content": payload.content,
        "created_at": utc_now(),
    }
    await chat_repo.add_message(user_msg_doc)

    # Detect URL or job description
    detected_url = (payload.job_url or "").strip() or extract_first_url(payload.content)
    detected_desc = (payload.job_description or "").strip() or (
        payload.content if _looks_like_job_description(payload.content) else None
    )

    # 1. Start a full investigation if URL or job description is provided
    if detected_url or detected_desc:
        if detected_url:
            try:
                detected_url = validate_public_http_url(detected_url)
            except UnsafeURLError as exc:
                err_msg_doc = {
                    "message_id": f"msg_{uuid.uuid4().hex[:12]}",
                    "session_id": session_id,
                    "role": "assistant",
                    "content": f"I couldn't investigate that URL because it failed safety validation: **{exc}**",
                    "created_at": utc_now(),
                }
                await chat_repo.add_message(err_msg_doc)
                return ChatMessageCreateResponse(
                    user_message=ChatMessageSchema(**user_msg_doc),
                    assistant_message=ChatMessageSchema(**err_msg_doc),
                    session_title=session.get("title", "New Investigation"),
                )

        job_id = f"job_{uuid.uuid4().hex[:12]}"
        recruiter_match = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", payload.content)
        recruiter_email = recruiter_match.group(0) if recruiter_match else None

        now = utc_now()
        await job_repo.create_job(
            {
                "job_id": job_id,
                "session_id": session_id,
                "job_url": detected_url,
                "job_description": detected_desc,
                "status": JobStatus.QUEUED.value,
                "progress": 5,
                "current_step": "Reading job listing",
                "steps_completed": [],
                "report_id": None,
                "error": None,
                "created_at": now,
                "updated_at": now,
            }
        )

        new_title = session.get("title", "New Investigation")
        if new_title == "New Investigation":
            new_title = (detected_url or payload.content)[:55]
        await chat_repo.update_session(
            session_id,
            {"active_job_id": job_id, "title": new_title},
        )

        schedule_investigation_job(
            job_id=job_id,
            job_url=detected_url,
            job_description=detected_desc,
            recruiter_email=recruiter_email,
            session_id=session_id,
        )

        assistant_msg_doc = {
            "message_id": f"msg_{uuid.uuid4().hex[:12]}",
            "session_id": session_id,
            "role": "assistant",
            "content": "I'll investigate the company, recruiter, and job listing using You.com Search, Extract, and Research APIs.",
            "job_id": job_id,
            "created_at": utc_now(),
        }
        await chat_repo.add_message(assistant_msg_doc)

        return ChatMessageCreateResponse(
            user_message=ChatMessageSchema(**user_msg_doc),
            assistant_message=ChatMessageSchema(**assistant_msg_doc),
            job_id=job_id,
            investigation_status=JobStatus.QUEUED,
            session_title=new_title,
        )

    # 2. Conversational follow-up or general question powered by Groq + You.com
    history = await chat_repo.get_messages(session_id, limit=12)
    active_report_id = session.get("active_report_id")
    report_doc = None
    evidence_sources: List[dict] = []

    if active_report_id:
        report_doc = await report_repo.get_report(active_report_id)
        if report_doc:
            evidence_sources = await report_repo.get_sources_for_report(active_report_id)

    fresh_results: Optional[List[NormalizedEvidence]] = None
    if needs_fresh_research(payload.content, report_doc):
        company = (report_doc or {}).get("company", "")
        search_query = (
            f"{company} {payload.content}"
            if company and company != "Unknown Company"
            else payload.content
        )
        try:
            fresh_results = await search_web_evidence(search_query, count=5, query_hint="general")
        except YouAPIError as exc:
            logger.warning("Fresh You.com search failed during follow-up: %s", exc)

    try:
        reply_text = await generate_conversational_reply(
            user_question=payload.content,
            report=report_doc,
            evidence_sources=evidence_sources,
            conversation_history=history,
            fresh_search_results=fresh_results,
        )
    except LLMServiceError as exc:
        logger.error("Gemini response generation failed: %s", exc)
        reply_text = (
            f"I couldn't generate an AI response right now because the Gemini service returned an error:\n\n"
            f"> {exc}\n\n"
            f"Please check `GEMINI_API_KEY` and `GEMINI_MODEL` in `backend/.env` and try again."
        )

    new_title = session.get("title", "New Investigation")
    if new_title == "New Investigation":
        new_title = payload.content[:55]
        await chat_repo.update_session(session_id, {"title": new_title})

    assistant_msg_doc = {
        "message_id": f"msg_{uuid.uuid4().hex[:12]}",
        "session_id": session_id,
        "role": "assistant",
        "content": reply_text,
        "report_id": active_report_id,
        "created_at": utc_now(),
    }
    await chat_repo.add_message(assistant_msg_doc)

    return ChatMessageCreateResponse(
        user_message=ChatMessageSchema(**user_msg_doc),
        assistant_message=ChatMessageSchema(**assistant_msg_doc),
        report_id=active_report_id,
        session_title=new_title,
    )
