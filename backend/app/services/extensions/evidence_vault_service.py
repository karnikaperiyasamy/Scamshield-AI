"""Tamper-evident Evidence Vault with SHA-256 digests and integrity verification."""

from datetime import datetime, timezone
import hashlib
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.extensions import EvidenceVaultItem
from app.models.user import User
from app.utils.exceptions import AppError, NotFoundError


def compute_evidence_sha256(content: str, file_name: str | None = None) -> str:
    payload = f"{content.strip()}|{file_name or ''}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


class EvidenceVaultService:
    """Owner-isolated cryptographic integrity vault for incident evidence."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()

    def _require_enabled(self) -> None:
        if not self.settings.FEATURE_EVIDENCE_VAULT:
            raise AppError("Evidence Vault is currently disabled.", status_code=503)

    def create_item(
        self,
        user: User,
        title: str,
        evidence_type: str,
        content_excerpt: str,
        case_id: uuid.UUID | None = None,
        file_name: str | None = None,
        file_size_bytes: int | None = None,
    ) -> dict:
        self._require_enabled()
        digest = compute_evidence_sha256(content_excerpt, file_name)
        item = EvidenceVaultItem(
            user_id=user.id,
            case_id=case_id,
            title=title.strip(),
            evidence_type=evidence_type.strip(),
            content_excerpt=content_excerpt.strip(),
            sha256_hash=digest,
            file_name=file_name,
            file_size_bytes=file_size_bytes,
            recorded_at=datetime.now(timezone.utc),
            verified_intact=True,
        )
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return self._serialize(item)

    def list_items(self, user: User) -> list[dict]:
        self._require_enabled()
        rows = self.db.execute(
            select(EvidenceVaultItem)
            .where(EvidenceVaultItem.user_id == user.id)
            .order_by(EvidenceVaultItem.created_at.desc())
        ).scalars().all()
        return [self._serialize(r) for r in rows]

    def verify_integrity(self, item_id: uuid.UUID, user: User) -> dict:
        self._require_enabled()
        item = self.db.execute(
            select(EvidenceVaultItem).where(
                EvidenceVaultItem.id == item_id,
                EvidenceVaultItem.user_id == user.id,
            )
        ).scalar_one_or_none()
        if item is None:
            raise NotFoundError("Evidence vault item not found.")

        recomputed = compute_evidence_sha256(item.content_excerpt, item.file_name)
        matches = recomputed == item.sha256_hash
        item.verified_intact = matches
        self.db.add(item)
        self.db.commit()
        return {
            **self._serialize(item),
            "recomputed_sha256": recomputed,
            "integrity_status": "INTACT_MATCH" if matches else "HASH_MISMATCH",
        }

    def delete_item(self, item_id: uuid.UUID, user: User) -> None:
        self._require_enabled()
        item = self.db.execute(
            select(EvidenceVaultItem).where(
                EvidenceVaultItem.id == item_id,
                EvidenceVaultItem.user_id == user.id,
            )
        ).scalar_one_or_none()
        if item is None:
            raise NotFoundError("Evidence vault item not found.")
        self.db.delete(item)
        self.db.commit()

    @staticmethod
    def _serialize(item: EvidenceVaultItem) -> dict:
        return {
            "id": str(item.id),
            "case_id": str(item.case_id) if item.case_id else None,
            "title": item.title,
            "evidence_type": item.evidence_type,
            "content_excerpt": item.content_excerpt,
            "sha256_hash": item.sha256_hash,
            "file_name": item.file_name,
            "file_size_bytes": item.file_size_bytes,
            "recorded_at": item.recorded_at.isoformat(),
            "verified_intact": item.verified_intact,
            "created_at": item.created_at.isoformat(),
        }
