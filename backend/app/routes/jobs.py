import uuid
from fastapi import APIRouter, HTTPException, status

from app.database.mongodb import get_database
from app.database.repositories.job_repo import JobRepository
from app.schemas.common import JobStatus, utc_now
from app.schemas.job import JobAnalyzeRequest, JobAnalyzeResponse, JobStatusResponse
from app.services.investigation_runner import schedule_investigation_job
from app.utils.security import UnsafeURLError, validate_public_http_url

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.post("/analyze", response_model=JobAnalyzeResponse, status_code=status.HTTP_202_ACCEPTED)
async def analyze_job(payload: JobAnalyzeRequest) -> JobAnalyzeResponse:
    validated_url = None
    if payload.job_url and payload.job_url.strip():
        try:
            validated_url = validate_public_http_url(payload.job_url)
        except UnsafeURLError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid or unsafe job_url: {exc}",
            ) from exc

    db = get_database()
    job_repo = JobRepository(db)

    job_id = f"job_{uuid.uuid4().hex[:12]}"
    now = utc_now()
    await job_repo.create_job(
        {
            "job_id": job_id,
            "session_id": payload.session_id,
            "job_url": validated_url,
            "job_description": payload.job_description,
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

    schedule_investigation_job(
        job_id=job_id,
        job_url=validated_url,
        job_description=payload.job_description,
        company_name=payload.company_name,
        job_title=payload.job_title,
        recruiter_email=payload.recruiter_email,
        session_id=payload.session_id,
    )

    return JobAnalyzeResponse(
        job_id=job_id,
        report_id=None,
        session_id=payload.session_id,
        status=JobStatus.QUEUED,
        progress=5,
        message="Job investigation started.",
    )


@router.get("/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str) -> JobStatusResponse:
    db = get_database()
    job_repo = JobRepository(db)
    doc = await job_repo.get_job(job_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job '{job_id}' not found.",
        )
    return JobStatusResponse(**doc)
