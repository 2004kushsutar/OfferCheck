import uuid
from fastapi import APIRouter, HTTPException, status

from app.database.mongodb import get_database
from app.database.repositories.chat_repo import ChatRepository
from app.database.repositories.job_repo import JobRepository
from app.database.repositories.report_repo import ReportRepository
from app.schemas.chat import (
    ChatMessageCreateRequest,
    ChatMessageCreateResponse,
    ChatMessageSchema,
    ChatSessionCreateResponse,
    ChatSessionDetailResponse,
)
from app.schemas.common import utc_now
from app.services.chat_service import handle_user_message

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/sessions", response_model=ChatSessionCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_chat_session() -> ChatSessionCreateResponse:
    db = get_database()
    chat_repo = ChatRepository(db)
    now = utc_now()
    session_doc = {
        "session_id": f"sess_{uuid.uuid4().hex[:12]}",
        "title": "New Investigation",
        "active_report_id": None,
        "active_job_id": None,
        "created_at": now,
        "updated_at": now,
    }
    await chat_repo.create_session(session_doc)
    return ChatSessionCreateResponse(**session_doc)


@router.get("/sessions/{session_id}", response_model=ChatSessionDetailResponse)
async def get_chat_session(session_id: str) -> ChatSessionDetailResponse:
    db = get_database()
    chat_repo = ChatRepository(db)
    session = await chat_repo.get_session(session_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chat session '{session_id}' not found.",
        )
    messages = await chat_repo.get_messages(session_id)
    return ChatSessionDetailResponse(
        session_id=session["session_id"],
        title=session.get("title", "New Investigation"),
        active_report_id=session.get("active_report_id"),
        active_job_id=session.get("active_job_id"),
        messages=[ChatMessageSchema(**m) for m in messages],
        created_at=session["created_at"],
        updated_at=session["updated_at"],
    )


@router.post("/sessions/{session_id}/messages", response_model=ChatMessageCreateResponse)
async def post_chat_message(
    session_id: str, payload: ChatMessageCreateRequest
) -> ChatMessageCreateResponse:
    db = get_database()
    chat_repo = ChatRepository(db)
    job_repo = JobRepository(db)
    report_repo = ReportRepository(db)
    try:
        return await handle_user_message(
            session_id=session_id,
            payload=payload,
            chat_repo=chat_repo,
            job_repo=job_repo,
            report_repo=report_repo,
        )
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
