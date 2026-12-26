import asyncio
import logging
import re
import uuid
from typing import List, Optional

from app.database.mongodb import get_database
from app.database.repositories.chat_repo import ChatRepository
from app.database.repositories.job_repo import JobRepository
from app.database.repositories.report_repo import ReportRepository
from app.schemas.common import JobStatus, NormalizedEvidence, SourceType, utc_now
from app.services.verification import evaluate_verification
from app.services.you_common import YouAPIError, YouConfigurationError
from app.services.you_extract import extract_url_evidence
from app.services.you_research import run_deep_research
from app.services.you_search import search_web_evidence
from app.utils.security import UnsafeURLError, extract_domain

logger = logging.getLogger(__name__)


def _infer_search_subject(
    job_url: Optional[str],
    job_description: Optional[str],
    company_hint: Optional[str],
    title_hint: Optional[str],
    extracted_title: Optional[str] = None,
) -> tuple[str, str]:
    company = (company_hint or "").strip()
    role = (title_hint or "").strip()

    text = job_description or ""
    if not company:
        m = re.search(r"(?:company|organization|employer)\s*[:\-]\s*([A-Z][A-Za-z0-9 &.,'-]{2,50})", text)
        if m:
            company = m.group(1).strip()
        elif job_url:
            dom = extract_domain(job_url)
            if dom and dom not in {
                "linkedin.com", "indeed.com", "glassdoor.com", "internshala.com", "naukri.com"
            }:
                company = dom.split(".")[0]

    if not role and extracted_title:
        role = extracted_title[:80]

    return company or "stated employer", role or "job offer"


async def run_investigation_job(
    job_id: str,
    job_url: Optional[str],
    job_description: Optional[str],
    company_name: Optional[str] = None,
    job_title: Optional[str] = None,
    recruiter_email: Optional[str] = None,
    session_id: Optional[str] = None,
) -> None:
    """Execute the multi-step You.com investigation pipeline asynchronously."""
    db = get_database()
    job_repo = JobRepository(db)
    report_repo = ReportRepository(db)
    chat_repo = ChatRepository(db)

    steps_completed: List[str] = []
    evidence_items: List[NormalizedEvidence] = []
    api_warnings: List[str] = []
    research_markdown = ""
    extracted_title: Optional[str] = None

    async def set_progress(step_label: str, progress: int) -> None:
        await job_repo.update_job(
            job_id,
            {
                "status": JobStatus.RUNNING.value,
                "progress": progress,
                "current_step": step_label,
                "steps_completed": list(steps_completed),
            },
        )

    try:
        # Step 1: Reading job listing
        await set_progress("Reading job listing", 15)
        if job_url:
            try:
                listing_ev = await extract_url_evidence(job_url, source_type=SourceType.JOB_LISTING)
                if listing_ev:
                    evidence_items.append(listing_ev)
                    extracted_title = listing_ev.title
            except YouConfigurationError:
                raise
            except UnsafeURLError as exc:
                raise YouAPIError(f"Invalid or unsafe job URL: {exc}") from exc
            except YouAPIError as exc:
                api_warnings.append(f"Job URL extraction failed: {exc}")
        steps_completed.append("Reading job listing")

        subject_company, subject_role = _infer_search_subject(
            job_url, job_description, company_name, job_title, extracted_title
        )

        # Step 2: Searching for company information
        await set_progress("Searching for company information", 35)
        try:
            company_results = await search_web_evidence(
                query=f'"{subject_company}" official website careers',
                count=6,
                query_hint="company",
            )
            evidence_items.extend(company_results)
        except YouConfigurationError:
            raise
        except YouAPIError as exc:
            api_warnings.append(f"Company web search failed: {exc}")
        steps_completed.append("Searching for company information")

        # Step 3: Investigating recruiter details & scam reports
        await set_progress("Investigating recruiter details", 55)
        scam_query = f'"{subject_company}" job scam OR recruitment fraud OR review'
        if recruiter_email and "@" in recruiter_email:
            scam_query = f'"{recruiter_email}" OR {scam_query}'
        try:
            scam_results = await search_web_evidence(
                query=scam_query,
                count=6,
                query_hint="scam",
            )
            evidence_items.extend(scam_results)
        except YouConfigurationError:
            raise
        except YouAPIError as exc:
            api_warnings.append(f"Recruiter/scam search failed: {exc}")

        # Optionally extract the top official company/careers URL discovered
        for ev in list(evidence_items):
            if ev.source_type in (SourceType.COMPANY_WEBSITE, SourceType.CAREERS_PAGE) and ev.url != job_url:
                try:
                    page_ev = await extract_url_evidence(ev.url, source_type=ev.source_type)
                    if page_ev and page_ev.extracted_content:
                        evidence_items.append(page_ev)
                except Exception:
                    pass
                break
        steps_completed.append("Investigating recruiter details")

        # Step 4: Checking suspicious recruitment indicators (You.com Research API)
        await set_progress("Checking suspicious recruitment indicators", 75)
        research_prompt = (
            f"Investigate the legitimacy of this job/internship opportunity.\n"
            f"Company: {subject_company}\n"
            f"Role: {subject_role}\n"
            f"Job URL: {job_url or 'Not provided'}\n"
            f"Recruiter Email: {recruiter_email or 'Not provided'}\n"
            f"Excerpt of Job Description: {(job_description or '')[:2500]}\n\n"
            f"Check: 1) Does the company have a verifiable official website and careers page? "
            f"2) Are there credible scam reports or complaints? "
            f"3) Are there conflicting details or suspicious recruitment practices?"
        )
        try:
            research_res = await run_deep_research(research_prompt, research_effort="standard")
            research_markdown = research_res.synthesized_markdown
            evidence_items.extend(research_res.evidence_items)
        except YouConfigurationError:
            raise
        except YouAPIError as exc:
            api_warnings.append(f"Deep research failed: {exc}")
        steps_completed.append("Checking suspicious recruitment indicators")

        # If every external API call failed and no evidence was gathered, fail explicitly
        if not evidence_items and api_warnings:
            raise YouAPIError("All You.com API research steps failed: " + "; ".join(api_warnings))

        # Step 5: Preparing verification report
        await set_progress("Preparing verification report", 90)
        report = evaluate_verification(
            job_id=job_id,
            session_id=session_id,
            job_url=job_url,
            job_description=job_description,
            evidence_items=evidence_items,
            research_markdown=research_markdown,
            company_hint=company_name or (subject_company if subject_company != "stated employer" else None),
            title_hint=job_title,
            recruiter_email=recruiter_email,
            api_warnings=api_warnings,
        )

        report_doc = report.model_dump(mode="json")
        sources_docs = report_doc.pop("sources", [])
        await report_repo.save_report(report_doc, sources_docs)

        steps_completed.append("Preparing verification report")
        await job_repo.update_job(
            job_id,
            {
                "status": JobStatus.COMPLETED.value,
                "progress": 100,
                "current_step": "Completed",
                "steps_completed": steps_completed,
                "report_id": report.report_id,
            },
        )

        if session_id:
            session_title = f"{report.company} — {report.job_title}"[:80]
            await chat_repo.update_session(
                session_id,
                {
                    "active_report_id": report.report_id,
                    "title": session_title,
                },
            )
            assistant_msg = {
                "message_id": f"msg_{uuid.uuid4().hex[:12]}",
                "session_id": session_id,
                "role": "assistant",
                "content": (
                    f"Investigation completed for **{report.job_title}** at **{report.company}**.\n\n"
                    f"**Risk Assessment:** {report.risk_level.value} ({report.risk_score}/100) · "
                    f"**Confidence:** {report.confidence.value} ({report.evidence_coverage}% coverage)\n\n"
                    f"{report.recommendation}\n\n"
                    f"You can inspect the full findings, evidence sources, and score breakdown in the verification panel, "
                    f"or ask me follow-up questions about this report."
                ),
                "report_id": report.report_id,
                "job_id": job_id,
                "created_at": utc_now(),
            }
            await chat_repo.add_message(assistant_msg)

    except Exception as exc:
        logger.exception("Investigation job %s failed: %s", job_id, exc)
        error_text = str(exc)
        await job_repo.update_job(
            job_id,
            {
                "status": JobStatus.FAILED.value,
                "progress": 100,
                "current_step": "Failed",
                "steps_completed": steps_completed,
                "error": error_text,
            },
        )
        if session_id:
            await chat_repo.add_message(
                {
                    "message_id": f"msg_{uuid.uuid4().hex[:12]}",
                    "session_id": session_id,
                    "role": "assistant",
                    "content": (
                        f"I couldn't complete the investigation because an error occurred:\n\n"
                        f"> {error_text}\n\n"
                        f"Please verify your You.com API configuration (`YDC_API_KEY`) or try again with a valid public job URL."
                    ),
                    "job_id": job_id,
                    "created_at": utc_now(),
                }
            )


def schedule_investigation_job(
    job_id: str,
    job_url: Optional[str],
    job_description: Optional[str],
    company_name: Optional[str] = None,
    job_title: Optional[str] = None,
    recruiter_email: Optional[str] = None,
    session_id: Optional[str] = None,
) -> asyncio.Task:
    return asyncio.create_task(
        run_investigation_job(
            job_id=job_id,
            job_url=job_url,
            job_description=job_description,
            company_name=company_name,
            job_title=job_title,
            recruiter_email=recruiter_email,
            session_id=session_id,
        )
    )
