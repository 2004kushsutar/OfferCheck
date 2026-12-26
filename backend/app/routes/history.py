from fastapi import APIRouter, Query

from app.database.mongodb import get_database
from app.database.repositories.chat_repo import ChatRepository
from app.database.repositories.report_repo import ReportRepository
from app.schemas.report import HistoryItem, HistoryListResponse

router = APIRouter(tags=["History"])


@router.get("/history", response_model=HistoryListResponse)
async def list_history(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> HistoryListResponse:
    db = get_database()
    chat_repo = ChatRepository(db)
    report_repo = ReportRepository(db)

    sessions, total = await chat_repo.list_sessions(limit=limit, offset=offset)
    items = []
    for s in sessions:
        sid = s["session_id"]
        last_msg = await chat_repo.get_last_message(sid)
        report = None
        if s.get("active_report_id"):
            report = await report_repo.get_report(s["active_report_id"])
        elif sid:
            report = await report_repo.get_latest_report_for_session(sid)

        items.append(
            HistoryItem(
                session_id=sid,
                title=s.get("title", "New Investigation"),
                last_message_preview=(last_msg.get("content", "")[:120] if last_msg else None),
                latest_report_id=report.get("report_id") if report else None,
                company=report.get("company") if report else None,
                job_title=report.get("job_title") if report else None,
                risk_score=report.get("risk_score") if report else None,
                risk_level=report.get("risk_level") if report else None,
                created_at=s["created_at"],
                updated_at=s["updated_at"],
            )
        )

    return HistoryListResponse(items=items, total=total, limit=limit, offset=offset)
