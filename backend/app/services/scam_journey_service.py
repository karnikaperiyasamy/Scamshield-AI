"""Scam Journey Intelligence & Explainable Relationship Engine (Modules 02 & 23)."""

from datetime import datetime, timezone
import re
from urllib.parse import urlparse
import uuid

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.scam_journey import (
    IncidentEvidence,
    IncidentTimelineEvent,
    SecurityIncident,
    ThreatRelationship,
)
from app.models.user import User
from app.schemas.scam_journey import (
    EvidenceCreateRequest,
    EvidenceItemResponse,
    GraphEdge,
    GraphNode,
    IncidentCreateRequest,
    IncidentDetailResponse,
    IncidentSummaryResponse,
    IncidentUpdateRequest,
    RelationshipCreateRequest,
    RelationshipItemResponse,
    TimelineEventResponse,
)
from app.services.rule_engine import EMAIL_ADDR_RE, PHONE_RE, UPI_ID_RE, URL_RE
from app.utils.exceptions import NotFoundError, ValidationAppError

JOURNEY_DISCLAIMER = (
    "Relationships indicate shared or similar indicators across submitted evidence only. "
    "They do not prove real-world identity or criminal guilt."
)


def extract_evidence_indicators(evidence_type: str, raw_value: str) -> dict:
    """Extract concrete observable indicators from raw evidence without inventing connections."""
    urls = sorted({u.lower().rstrip(".,)") for u in URL_RE.findall(raw_value)})
    domains = sorted(
        {
            (urlparse(u if u.startswith("http") else f"http://{u}").hostname or "").lower()
            for u in urls
            if urlparse(u if u.startswith("http") else f"http://{u}").hostname
        }
    )
    phones = sorted({re.sub(r"\D", "", m.group(0))[-10:] for m in PHONE_RE.finditer(raw_value)})
    if evidence_type == "phone":
        digits = re.sub(r"\D", "", raw_value)
        if len(digits) >= 10:
            phones = sorted(set(phones) | {digits[-10:]})

    emails = sorted({m.group(0).lower() for m in re.finditer(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", raw_value)})
    upis = sorted({m.group(0).lower() for m in UPI_ID_RE.finditer(raw_value)})
    tokens = sorted(
        {
            tok
            for tok in re.findall(r"[a-z0-9]{4,}", raw_value.lower())
            if tok not in {"http", "https", "www", "this", "that", "your", "with", "from"}
        }
    )[:25]

    return {
        "urls": urls,
        "domains": domains,
        "phones": phones,
        "emails": emails,
        "upis": upis,
        "keywords": tokens,
    }


class ScamJourneyService:
    """Manages incidents, evidence items, timelines, and explainable relationship edges."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create_incident(self, payload: IncidentCreateRequest, user: User) -> IncidentDetailResponse:
        now = datetime.now(timezone.utc)
        incident = SecurityIncident(
            user_id=user.id,
            title=payload.title,
            description=payload.description,
            suspected_category=payload.suspected_category,
            status="NEW",
            incident_date=payload.incident_date or now,
            notes=payload.notes,
            actions_taken=[],
        )
        self.db.add(incident)
        self.db.flush()

        self.db.add(
            IncidentTimelineEvent(
                incident_id=incident.id,
                event_type="incident_created",
                title="Incident Created",
                detail=f"Opened incident '{incident.title}' ({incident.suspected_category}).",
                event_at=incident.incident_date,
            )
        )
        self.db.commit()
        return self.get_incident_detail(incident.id, user)

    def list_incidents(self, user: User) -> list[IncidentSummaryResponse]:
        stmt = (
            select(SecurityIncident)
            .where(SecurityIncident.user_id == user.id)
            .order_by(SecurityIncident.updated_at.desc())
        )
        rows = self.db.execute(stmt).scalars().all()
        return [IncidentSummaryResponse.model_validate(r) for r in rows]

    def get_incident_detail(self, incident_id: uuid.UUID, user: User) -> IncidentDetailResponse:
        incident = self._get_owned_incident(incident_id, user)

        ev_rows = list(
            self.db.execute(
                select(IncidentEvidence)
                .where(IncidentEvidence.incident_id == incident.id)
                .order_by(IncidentEvidence.observed_at.asc(), IncidentEvidence.created_at.asc())
            )
            .scalars()
            .all()
        )
        rel_rows = list(
            self.db.execute(
                select(ThreatRelationship)
                .where(ThreatRelationship.incident_id == incident.id)
                .order_by(ThreatRelationship.created_at.asc())
            )
            .scalars()
            .all()
        )
        tl_rows = list(
            self.db.execute(
                select(IncidentTimelineEvent)
                .where(IncidentTimelineEvent.incident_id == incident.id)
                .order_by(IncidentTimelineEvent.event_at.asc())
            )
            .scalars()
            .all()
        )

        nodes = [
            GraphNode(
                id=str(ev.id),
                kind=ev.evidence_type,
                label=ev.label,
                source=ev.source,
                verified=ev.is_verified,
                indicators=ev.extracted_indicators,
            )
            for ev in ev_rows
        ]
        edges = [
            GraphEdge(
                id=str(rel.id),
                source=str(rel.source_evidence_id),
                target=str(rel.target_evidence_id),
                relationship_type=rel.relationship_type,
                confidence=rel.confidence,
                explanation=rel.explanation,
                validated=rel.is_validated,
            )
            for rel in rel_rows
        ]

        unverified: list[str] = []
        for ev in ev_rows:
            if not ev.is_verified:
                for key in ("urls", "phones", "emails", "upis"):
                    for val in ev.extracted_indicators.get(key, []):
                        if val not in unverified:
                            unverified.append(val)

        return IncidentDetailResponse(
            incident=IncidentSummaryResponse.model_validate(incident),
            evidence=[EvidenceItemResponse.model_validate(e) for e in ev_rows],
            relationships=[RelationshipItemResponse.model_validate(r) for r in rel_rows],
            timeline=[TimelineEventResponse.model_validate(t) for t in tl_rows],
            graph_nodes=nodes,
            graph_edges=edges,
            unverified_indicators=unverified,
            disclaimer=JOURNEY_DISCLAIMER,
        )

    def update_incident(
        self, incident_id: uuid.UUID, payload: IncidentUpdateRequest, user: User
    ) -> IncidentDetailResponse:
        incident = self._get_owned_incident(incident_id, user)
        if payload.status is not None and payload.status != incident.status:
            old = incident.status
            incident.status = payload.status
            self.db.add(
                IncidentTimelineEvent(
                    incident_id=incident.id,
                    event_type="status_changed",
                    title=f"Status Updated: {payload.status}",
                    detail=f"Incident status moved from {old} to {payload.status}.",
                    event_at=datetime.now(timezone.utc),
                )
            )
        if payload.notes is not None:
            incident.notes = payload.notes
        if payload.actions_taken is not None:
            incident.actions_taken = payload.actions_taken
        self.db.add(incident)
        self.db.commit()
        return self.get_incident_detail(incident.id, user)

    def add_evidence(
        self, incident_id: uuid.UUID, payload: EvidenceCreateRequest, user: User
    ) -> IncidentDetailResponse:
        incident = self._get_owned_incident(incident_id, user)
        indicators = extract_evidence_indicators(payload.evidence_type, payload.raw_value)
        observed = payload.observed_at or datetime.now(timezone.utc)

        new_ev = IncidentEvidence(
            incident_id=incident.id,
            user_id=user.id,
            evidence_type=payload.evidence_type,
            label=payload.label,
            raw_value=payload.raw_value,
            source=payload.source,
            is_verified=payload.is_verified,
            extracted_indicators=indicators,
            linked_scan_id=payload.linked_scan_id,
            observed_at=observed,
        )
        self.db.add(new_ev)
        self.db.flush()

        self.db.add(
            IncidentTimelineEvent(
                incident_id=incident.id,
                event_type="evidence_added",
                title=f"Evidence Added ({payload.evidence_type})",
                detail=f"{payload.label} [{payload.source}]",
                event_at=observed,
            )
        )

        # Recompute explainable relationships against existing evidence in this incident
        existing_rows = list(
            self.db.execute(
                select(IncidentEvidence).where(
                    IncidentEvidence.incident_id == incident.id,
                    IncidentEvidence.id != new_ev.id,
                )
            )
            .scalars()
            .all()
        )
        for other in existing_rows:
            self._evaluate_pair_relationships(incident.id, new_ev, other)

        self.db.commit()
        return self.get_incident_detail(incident.id, user)

    def add_manual_relationship(
        self, incident_id: uuid.UUID, payload: RelationshipCreateRequest, user: User
    ) -> IncidentDetailResponse:
        incident = self._get_owned_incident(incident_id, user)
        if payload.source_evidence_id == payload.target_evidence_id:
            raise ValidationAppError("Cannot link an evidence item to itself.")

        src = self.db.execute(
            select(IncidentEvidence).where(
                IncidentEvidence.id == payload.source_evidence_id,
                IncidentEvidence.incident_id == incident.id,
            )
        ).scalar_one_or_none()
        tgt = self.db.execute(
            select(IncidentEvidence).where(
                IncidentEvidence.id == payload.target_evidence_id,
                IncidentEvidence.incident_id == incident.id,
            )
        ).scalar_one_or_none()
        if src is None or tgt is None:
            raise NotFoundError("One or both evidence items were not found in this incident.")

        self.db.add(
            ThreatRelationship(
                incident_id=incident.id,
                source_evidence_id=src.id,
                target_evidence_id=tgt.id,
                relationship_type="USER_ASSOCIATED",
                confidence=0.65,
                explanation=payload.explanation,
                is_validated=False,
            )
        )
        self.db.commit()
        return self.get_incident_detail(incident.id, user)

    def delete_incident(self, incident_id: uuid.UUID, user: User) -> None:
        incident = self._get_owned_incident(incident_id, user)
        self.db.delete(incident)
        self.db.commit()

    def _get_owned_incident(self, incident_id: uuid.UUID, user: User) -> SecurityIncident:
        stmt = select(SecurityIncident).where(
            SecurityIncident.id == incident_id,
            SecurityIncident.user_id == user.id,
        )
        row = self.db.execute(stmt).scalar_one_or_none()
        if row is None:
            raise NotFoundError("Incident not found.")
        return row

    def _evaluate_pair_relationships(
        self, incident_id: uuid.UUID, a: IncidentEvidence, b: IncidentEvidence
    ) -> None:
        """Create explainable edges ONLY when concrete shared indicators exist (never time proximity alone)."""
        ind_a = a.extracted_indicators or {}
        ind_b = b.extracted_indicators or {}

        shared_urls = sorted(set(ind_a.get("urls", [])) & set(ind_b.get("urls", [])))
        if shared_urls:
            self._add_rel(
                incident_id, a.id, b.id, "SAME_URL", 0.92,
                f"Both evidence items reference the exact URL: {shared_urls[0]}",
                validated=True,
            )
            return

        shared_domains = sorted(set(ind_a.get("domains", [])) & set(ind_b.get("domains", [])))
        if shared_domains:
            self._add_rel(
                incident_id, a.id, b.id, "POSSIBLY_RELATED", 0.78,
                f"Both evidence items reference the same domain: {shared_domains[0]}",
                validated=True,
            )
            return

        shared_phones = sorted(set(ind_a.get("phones", [])) & set(ind_b.get("phones", [])))
        if shared_phones:
            self._add_rel(
                incident_id, a.id, b.id, "SAME_PHONE", 0.90,
                f"Both evidence items contain the phone number ending in {shared_phones[0][-4:]}.",
                validated=True,
            )
            return

        shared_upis = sorted(set(ind_a.get("upis", [])) & set(ind_b.get("upis", [])))
        if shared_upis:
            self._add_rel(
                incident_id, a.id, b.id, "POSSIBLY_RELATED", 0.90,
                f"Both evidence items reference UPI handle {shared_upis[0]}.",
                validated=True,
            )
            return

        shared_emails = sorted(set(ind_a.get("emails", [])) & set(ind_b.get("emails", [])))
        if shared_emails:
            self._add_rel(
                incident_id, a.id, b.id, "SAME_EMAIL", 0.88,
                f"Both evidence items share email address {shared_emails[0]}.",
                validated=True,
            )
            return

        kw_a = set(ind_a.get("keywords", []))
        kw_b = set(ind_b.get("keywords", []))
        overlap = kw_a & kw_b
        if len(overlap) >= 4:
            self._add_rel(
                incident_id, a.id, b.id, "SIMILAR_MESSAGE", 0.62,
                f"Evidence items share {len(overlap)} distinctive terms (e.g., {', '.join(sorted(overlap)[:4])}).",
                validated=False,
            )

    def _add_rel(
        self,
        incident_id: uuid.UUID,
        src_id: uuid.UUID,
        tgt_id: uuid.UUID,
        rel_type: str,
        confidence: float,
        explanation: str,
        validated: bool,
    ) -> None:
        self.db.add(
            ThreatRelationship(
                incident_id=incident_id,
                source_evidence_id=src_id,
                target_evidence_id=tgt_id,
                relationship_type=rel_type,
                confidence=confidence,
                explanation=explanation,
                is_validated=validated,
            )
        )
