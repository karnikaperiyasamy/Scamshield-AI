"""Scam campaign clustering across validated reports, indicators, and user-scoped incidents."""

from collections import defaultdict
from datetime import datetime, timezone
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.ecosystem import CommunityReport
from app.models.extensions import ScamCampaign, ThreatIndicator
from app.models.scam_journey import IncidentEvidence, SecurityIncident
from app.models.user import User
from app.utils.exceptions import AppError

DOMAIN_RE = re.compile(r"https?://([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})", re.IGNORECASE)
UPI_RE = re.compile(r"\b[a-zA-Z0-9._-]{2,}@(okaxis|oksbi|okicici|okhdfcbank|ybl|ibl|axl|paytm|upi|apl|fbl)\b", re.IGNORECASE)
PHONE_RE = re.compile(r"(?:\+?91[\s-]?)?([6-9]\d{9})\b")


def extract_cluster_keys(text: str) -> list[tuple[str, str]]:
    """Extract normalized indicator pairs (type, value) without falsely over-linking generic words."""
    keys: list[tuple[str, str]] = []
    for m in DOMAIN_RE.finditer(text):
        keys.append(("domain", m.group(1).lower()))
    for m in UPI_RE.finditer(text):
        keys.append(("upi", m.group(0).lower()))
    for m in PHONE_RE.finditer(text):
        keys.append(("phone", m.group(1)))
    # Deduplicate while preserving order
    seen: set[tuple[str, str]] = set()
    unique: list[tuple[str, str]] = []
    for pair in keys:
        if pair not in seen:
            seen.add(pair)
            unique.append(pair)
    return unique


class CampaignClusteringService:
    """Identifies recurring indicator clusters safely respecting tenant isolation & validation boundaries."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()

    def _require_enabled(self) -> None:
        if not self.settings.FEATURE_CAMPAIGN_CLUSTERING:
            raise AppError("Campaign clustering is currently disabled.", status_code=503)

    def get_campaigns_for_user(self, user: User) -> dict:
        self._require_enabled()

        # 1. Global campaigns derived strictly from analyst-validated community reports or verified feeds
        validated_reports = self.db.execute(
            select(CommunityReport).where(CommunityReport.status == "VALIDATED")
        ).scalars().all()
        verified_indicators = self.db.execute(
            select(ThreatIndicator).where(ThreatIndicator.verified.is_(True))
        ).scalars().all()
        persisted_campaigns = self.db.execute(
            select(ScamCampaign).order_by(ScamCampaign.report_count.desc())
        ).scalars().all()

        # 2. User-scoped personal indicator clusters across their own Scam Journey incidents
        user_incidents = self.db.execute(
            select(SecurityIncident).where(SecurityIncident.user_id == user.id)
        ).scalars().all()
        incident_map = {inc.id: inc for inc in user_incidents}
        user_evidence = (
            self.db.execute(
                select(IncidentEvidence).where(IncidentEvidence.incident_id.in_(list(incident_map.keys())))
            ).scalars().all()
            if incident_map
            else []
        )

        personal_buckets: dict[tuple[str, str], list[str]] = defaultdict(list)
        for ev in user_evidence:
            for ind_type, ind_val in extract_cluster_keys(ev.raw_value):
                inc = incident_map.get(ev.incident_id)
                label = inc.title if inc else str(ev.incident_id)
                if label not in personal_buckets[(ind_type, ind_val)]:
                    personal_buckets[(ind_type, ind_val)].append(label)

        personal_clusters = [
            {
                "indicator_type": k[0],
                "indicator_value": k[1],
                "matched_incidents": titles,
                "incident_count": len(titles),
                "confidence": round(min(0.95, 0.55 + 0.15 * len(titles)), 2),
                "explanation": f"Shared {k[0]} indicator '{k[1]}' observed across {len(titles)} of your incidents.",
            }
            for k, titles in personal_buckets.items()
            if len(titles) >= 1
        ]
        personal_clusters.sort(key=lambda c: c["incident_count"], reverse=True)

        # Build validated global patterns safely (never including PENDING_REVIEW user reports)
        global_clusters: list[dict] = [
            {
                "id": str(c.id),
                "name": c.name,
                "category": c.category,
                "primary_indicator": c.primary_indicator,
                "indicator_type": c.indicator_type,
                "report_count": c.report_count,
                "confidence": c.confidence,
                "status": c.status,
                "summary": c.summary,
            }
            for c in persisted_campaigns
        ]

        # Dynamically cluster any validated community reports sharing an indicator
        val_buckets: dict[str, list[CommunityReport]] = defaultdict(list)
        for rep in validated_reports:
            key = (rep.indicator_value or rep.scam_category).strip().lower()
            val_buckets[key].append(rep)

        for key, reps in val_buckets.items():
            if not any(c["primary_indicator"].lower() == key for c in global_clusters):
                global_clusters.append(
                    {
                        "id": f"validated-{reps[0].id}",
                        "name": f"{reps[0].scam_category} Cluster ({reps[0].region})",
                        "category": reps[0].scam_category,
                        "primary_indicator": reps[0].indicator_value or reps[0].scam_category,
                        "indicator_type": "community_validated",
                        "report_count": len(reps),
                        "confidence": round(sum(r.confidence for r in reps) / len(reps), 2),
                        "status": "CONFIRMED_PATTERN" if len(reps) >= 2 else "MONITORING",
                        "summary": reps[0].pattern_summary,
                    }
                )

        return {
            "personal_clusters": personal_clusters,
            "validated_campaigns": global_clusters,
            "verified_indicator_count": len(verified_indicators),
            "transparency_note": (
                "Personal clusters reflect only indicators saved inside your own account. "
                "Global campaigns include only analyst-validated patterns—never unverified community accusations."
            ),
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }
