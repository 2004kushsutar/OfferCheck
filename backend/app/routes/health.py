from fastapi import APIRouter

from app.config import get_settings
from app.database.mongodb import mongo_manager
from app.schemas.common import APIInfoResponse, HealthResponse

router = APIRouter(tags=["General"])


@router.get("", response_model=APIInfoResponse)
@router.get("/", response_model=APIInfoResponse, include_in_schema=False)
async def get_api_info() -> APIInfoResponse:
    settings = get_settings()
    return APIInfoResponse(
        name=settings.app_name,
        version=settings.app_version,
        status="operational",
        docs_url="/docs",
        endpoints={
            "health": "/api/health",
            "history": "/api/history",
            "analyze_job": "/api/jobs/analyze",
            "job_status": "/api/jobs/{job_id}",
            "report": "/api/reports/{report_id}",
            "chat_sessions": "/api/chat/sessions",
        },
    )


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    settings = get_settings()
    db_ok = await mongo_manager.ping()
    return HealthResponse(
        status="healthy" if db_ok else "degraded",
        database=settings.mongodb_db_name,
        database_connected=db_ok,
        you_api_configured=settings.has_you_api_key,
        groq_api_configured=settings.has_groq_api_key,
        gemini_api_configured=settings.has_gemini_api_key,
    )
