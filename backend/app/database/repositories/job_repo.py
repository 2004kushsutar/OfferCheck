from datetime import datetime, timezone
from typing import Any, Dict, Optional
from motor.motor_asyncio import AsyncIOMotorDatabase


def _clean_doc(doc: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if doc is None:
        return None
    doc.pop("_id", None)
    return doc


class JobRepository:
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.jobs = db.jobs

    async def create_job(self, job_doc: Dict[str, Any]) -> Dict[str, Any]:
        await self.jobs.insert_one(dict(job_doc))
        return job_doc

    async def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        doc = await self.jobs.find_one({"job_id": job_id})
        return _clean_doc(doc)

    async def update_job(self, job_id: str, updates: Dict[str, Any]) -> None:
        updates["updated_at"] = datetime.now(timezone.utc)
        await self.jobs.update_one({"job_id": job_id}, {"$set": updates})
