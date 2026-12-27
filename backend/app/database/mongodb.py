import logging
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING

from app.config import get_settings

logger = logging.getLogger(__name__)


class MongoDBManager:
    """Manages the async Motor MongoDB client, database handle, and indexes."""

    def __init__(self) -> None:
        self.client: Optional[AsyncIOMotorClient] = None
        self.db: Optional[AsyncIOMotorDatabase] = None

    async def connect(self) -> None:
        settings = get_settings()
        try:
            self.client = AsyncIOMotorClient(
                settings.mongodb_uri,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=5000,
            )
            self.db = self.client[settings.mongodb_db_name]
            await self.client.admin.command("ping")
            await self._ensure_indexes()
            logger.info("Connected to MongoDB database '%s'.", settings.mongodb_db_name)
        except Exception as exc:
            self.client = None
            self.db = None
            logger.warning("MongoDB connection/index setup failed at startup: %s", exc)

    async def disconnect(self) -> None:
        if self.client is not None:
            self.client.close()
            self.client = None
            self.db = None

    async def ping(self) -> bool:
        if self.client is None:
            return False
        try:
            await self.client.admin.command("ping")
            return True
        except Exception:
            return False

    async def _ensure_indexes(self) -> None:
        if self.db is None:
            return
        await self.db.chat_sessions.create_index([("session_id", ASCENDING)], unique=True)
        await self.db.chat_sessions.create_index([("updated_at", DESCENDING)])

        await self.db.chat_messages.create_index([("message_id", ASCENDING)], unique=True)
        await self.db.chat_messages.create_index(
            [("session_id", ASCENDING), ("created_at", ASCENDING)]
        )

        await self.db.jobs.create_index([("job_id", ASCENDING)], unique=True)
        await self.db.jobs.create_index([("session_id", ASCENDING), ("created_at", DESCENDING)])

        await self.db.verification_reports.create_index([("report_id", ASCENDING)], unique=True)
        await self.db.verification_reports.create_index([("job_id", ASCENDING)])
        await self.db.verification_reports.create_index([("session_id", ASCENDING)])
        await self.db.verification_reports.create_index([("created_at", DESCENDING)])

        await self.db.evidence_sources.create_index([("source_id", ASCENDING)], unique=True)
        await self.db.evidence_sources.create_index([("report_id", ASCENDING)])
        await self.db.evidence_sources.create_index([("retrieved_at", DESCENDING)])


mongo_manager = MongoDBManager()


def get_database() -> AsyncIOMotorDatabase:
    if mongo_manager.db is None:
        raise RuntimeError("MongoDB database is not initialized.")
    return mongo_manager.db
