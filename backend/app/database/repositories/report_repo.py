from typing import Any, Dict, List, Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING


def _clean_doc(doc: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if doc is None:
        return None
    doc.pop("_id", None)
    return doc


class ReportRepository:
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.reports = db.verification_reports
        self.sources = db.evidence_sources

    async def save_report(
        self, report_doc: Dict[str, Any], source_docs: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        await self.reports.insert_one(dict(report_doc))
        if source_docs:
            await self.sources.insert_many([dict(s) for s in source_docs])
        return report_doc

    async def get_report(self, report_id: str) -> Optional[Dict[str, Any]]:
        doc = await self.reports.find_one({"report_id": report_id})
        return _clean_doc(doc)

    async def get_latest_report_for_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        doc = await self.reports.find_one(
            {"session_id": session_id},
            sort=[("created_at", DESCENDING)],
        )
        return _clean_doc(doc)

    async def get_sources_for_report(self, report_id: str) -> List[Dict[str, Any]]:
        cursor = self.sources.find({"report_id": report_id}).sort("retrieved_at", ASCENDING)
        docs = [_clean_doc(d) for d in await cursor.to_list(length=100)]
        return [d for d in docs if d is not None]
