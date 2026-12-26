import re
import uuid
from typing import Any, Dict, Optional

from app.database.repositories.chat_repo import ChatRepository
from app.database.repositories.job_repo import JobRepository
from app.database.repositories.report_repo import ReportRepository
from app.schemas.chat import ChatMessageCreateRequest, ChatMessageCreateResponse, ChatMessageSchema
from app.schemas.common import JobStatus, utc_now
from app.services.investigation_runner import schedule_investigation_job
from app.services.you_common import YouAPIError
from app.services.you_search import search_web_evidence
from app.utils.security import UnsafeURLError, extract_first_url, validate_public_http_url


FOLLOWUP_KEYWORDS = (
    "why",
    "score",
    "risk",
    "warning",
    "indicator",
    "source",
    "evidence",
    "safe",
    "legit",
    "legitimate",
    "recommend",
    "report",
    "this job",
    "this company",
    "this offer",
    "this recruiter",
    "positive",
    "confidence",
)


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


def _is_report_followup(text: str) -> bool:
    lower = text.lower()
    return any(kw in lower for kw in FOLLOWUP_KEYWORDS)


def _answer_from_report(question: str, report: Dict[str, Any]) -> str:
    lower = question.lower()
    company = report.get("company", "the company")
    title = report.get("job_title", "the role")
    score = report.get("risk_score", 0)
    level = report.get("risk_level", "Moderate Risk")
    findings = report.get("findings", [])
    positives = report.get("positive_indicators", [])

    if "why" in lower or "score" in lower or "risk" in lower or "warning" in lower:
        lines = [
            f"For **{title}** at **{company}**, the risk score is **{score}/100 ({level})**.",
            f"\n{report.get('score_explanation', '')}",
        ]
        if findings:
            lines.append("\n**Key warning signs detected:**")
            for f in findings:
                excerpt = f" — *\"{f['evidence_excerpt']}\"*" if f.get("evidence_excerpt") else ""
                lines.append(f"- **{f['title']}** (+{f['weight']} pts): {f['description']}{excerpt}")
        else:
            lines.append("\nNo specific fraud warning signs were matched in the analyzed evidence.")
        if positives:
            lines.append("\n**Positive indicators:**")
            for p in positives:
                lines.append(f"- **{p['title']}** (-{p['weight']} pts): {p['description']}")
        return "\n".join(lines)

    if "source" in lower or "evidence" in lower:
        sources = report.get("sources", [])
        if not sources:
            return f"No external sources were persisted for **{title}** at **{company}**."
        lines = [f"Here are the top evidence sources used for **{company}** ({len(sources)} total):"]
        for s in sources[:6]:
            lines.append(f"- [{s['title']}]({s['url']}) ({s['source_type']})")
        return "\n".join(lines)

    if "recommend" in lower or "safe" in lower or "legit" in lower or "apply" in lower:
        return (
            f"**Recommendation for {title} at {company} ({level}, {score}/100):**\n\n"
            f"{report.get('recommendation', '')}\n\n"
            f"Confidence is **{report.get('confidence', 'Medium')}** with **{report.get('evidence_coverage', 0)}%** evidence coverage."
        )

    return (
        f"Based on the verification report for **{title}** at **{company}** ({level}, {score}/100):\n\n"
        f"{report.get('summary', '')}\n\n"
        f"{report.get('recommendation', '')}"
    )


async def handle_user_message(
    session_id: str,
    payload: ChatMessageCreateRequest,
    chat_repo: ChatRepository,
    job_repo: JobRepository,
    report_repo: ReportRepository,
) -> ChatMessageCreateResponse:
    """Process a user chat message: start an investigation, answer a report follow-up, or run general company Q&A."""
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

    # 2. Check if this is a follow-up to an active report in the session
    active_report_id = session.get("active_report_id")
    if active_report_id and _is_report_followup(payload.content):
        report_doc = await report_repo.get_report(active_report_id)
        if report_doc:
            report_doc["sources"] = await report_repo.get_sources_for_report(active_report_id)
            reply_text = _answer_from_report(payload.content, report_doc)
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
                session_title=session.get("title", "Investigation"),
            )

    # 3. General question (e.g. "Verify Acme Corp" or general recruitment safety question)
    # Do NOT apply previous job's findings to an unrelated question!
    try:
        search_results = await search_web_evidence(payload.content, count=4, query_hint="general")
        if search_results:
            lines = ["Here is what I found from live web search:"]
            for ev in search_results[:4]:
                lines.append(f"- **[{ev.title}]({ev.url})**: {ev.evidence_summary}")
            lines.append(
                "\nIf you'd like a full risk score and verification report, paste the **job listing URL** or **full job description**."
            )
            reply_text = "\n".join(lines)
        else:
            reply_text = (
                "I couldn't find specific web results for that query. "
                "Paste a **job listing URL** or **job description** to run a full OfferCheck investigation."
            )
    except YouAPIError as exc:
        reply_text = (
            f"I couldn't run a live web search right now ({exc}). "
            "You can still paste a job URL or description once `YDC_API_KEY` is configured."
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
        "created_at": utc_now(),
    }
    await chat_repo.add_message(assistant_msg_doc)
    return ChatMessageCreateResponse(
        user_message=ChatMessageSchema(**user_msg_doc),
        assistant_message=ChatMessageSchema(**assistant_msg_doc),
        session_title=new_title,
    )
