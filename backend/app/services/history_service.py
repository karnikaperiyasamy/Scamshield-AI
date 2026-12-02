"""Service layer for owner-isolated scan history retrieval and deletion."""

import uuid

from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.message_repository import MessageRepository
from app.schemas.auth import MessageResponse
from app.schemas.message import ScanHistoryItem, ScanHistoryListResponse
from app.utils.exceptions import NotFoundError


class HistoryService:
    """Provides authenticated cloud scan history operations."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = MessageRepository(db)

    def list_history(
        self,
        user: User,
        limit: int = 20,
        offset: int = 0,
        risk_category: str | None = None,
        category: str | None = None,
        search: str | None = None,
    ) -> ScanHistoryListResponse:
        items, total = self.repo.list_user_scans(
            user_id=user.id,
            limit=limit,
            offset=offset,
            risk_category=risk_category,
            category=category,
            search=search,
        )
        return ScanHistoryListResponse(
            items=[ScanHistoryItem.model_validate(item) for item in items],
            total=total,
            limit=limit,
            offset=offset,
        )

    def get_scan_detail(self, scan_id: uuid.UUID, user: User) -> ScanHistoryItem:
        scan = self.repo.get_user_scan(scan_id=scan_id, user_id=user.id)
        if scan is None:
            raise NotFoundError("Scan record not found.")
        return ScanHistoryItem.model_validate(scan)

    def delete_scan(self, scan_id: uuid.UUID, user: User) -> MessageResponse:
        deleted = self.repo.delete_user_scan(scan_id=scan_id, user_id=user.id)
        if not deleted:
            raise NotFoundError("Scan record not found.")
        self.db.commit()
        return MessageResponse(message="Scan deleted from your history.")

    def clear_history(self, user: User) -> MessageResponse:
        count = self.repo.delete_all_user_scans(user_id=user.id)
        self.db.commit()
        return MessageResponse(message=f"Deleted {count} scan(s) from your history.")
