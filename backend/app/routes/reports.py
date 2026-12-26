from fastapi import APIRouter, HTTPException, status

from app.database.mongodb import get_database
from app.database.repositories.report_repo import ReportRepository
from app.schemas.report import EvidenceSourceResponse, VerificationReportResponse

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/{report_id}", response_model=VerificationReportResponse)
async def get_report(report_id: str) -> VerificationReportResponse:
    db = get_database()
    report_repo = ReportRepository(db)
    doc = await report_repo.get_report(report_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Report '{report_id}' not found.",
        )
    sources_docs = await report_repo.get_sources_for_report(report_id)
    doc["sources"] = [EvidenceSourceResponse(**s) for s in sources_docs]
    return VerificationReportResponse(**doc)
