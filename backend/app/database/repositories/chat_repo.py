from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING


def _clean_doc(doc: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if doc is None:
        return None
    doc.pop("_id", None)
    return doc


class ChatRepository:
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.sessions = db.chat_sessions
        self.messages = db.chat_messages

    async def create_session(self, session_doc: Dict[str, Any]) -> Dict[str, Any]:
        await self.sessions.insert_one(dict(session_doc))
        return session_doc

    async def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        doc = await self.sessions.find_one({"session_id": session_id})
        return _clean_doc(doc)

    async def update_session(self, session_id: str, updates: Dict[str, Any]) -> None:
        updates["updated_at"] = datetime.now(timezone.utc)
        await self.sessions.update_one({"session_id": session_id}, {"$set": updates})

    async def list_sessions(self, limit: int = 20, offset: int = 0) -> tuple[List[Dict[str, Any]], int]:
        total = await self.sessions.count_documents({})
        cursor = (
            self.sessions.find({})
            .sort("updated_at", DESCENDING)
            .skip(offset)
            .limit(limit)
        )
        docs = [_clean_doc(d) for d in await cursor.to_list(length=limit)]
        return [d for d in docs if d is not None], total

    async def add_message(self, message_doc: Dict[str, Any]) -> Dict[str, Any]:
        await self.messages.insert_one(dict(message_doc))
        await self.sessions.update_one(
            {"session_id": message_doc["session_id"]},
            {"$set": {"updated_at": datetime.now(timezone.utc)}},
        )
        return message_doc

    async def get_messages(self, session_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        cursor = (
            self.messages.find({"session_id": session_id})
            .sort("created_at", ASCENDING)
            .limit(limit)
        )
        docs = [_clean_doc(d) for d in await cursor.to_list(length=limit)]
        return [d for d in docs if d is not None]

    async def get_last_message(self, session_id: str) -> Optional[Dict[str, Any]]:
        doc = await self.messages.find_one(
            {"session_id": session_id},
            sort=[("created_at", DESCENDING)],
        )
        return _clean_doc(doc)
