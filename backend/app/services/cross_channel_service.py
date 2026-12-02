"""Real Cross-Channel Scam Intelligence correlation across user-owned PostgreSQL records."""

from datetime import datetime
import re
from urllib.parse import urlparse
import uuid

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.analyzers import JobAnalysis, LoanAnalysis, QRScan
from app.models.message_scan import MessageScan
from app.models.scam_journey import IncidentEvidence, SecurityIncident
from app.models.url_scan import URLScan
from app.models.user import User
from app.services.rule_engine import PHONE_RE, UPI_ID_RE, URL_RE

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")


class CrossChannelHit(BaseModel):
    channel: str
    record_id: str
    matched_indicator_type: str
    matched_indicator_value: str
    summary: str
    risk_category: str | None = None
    created_at: datetime


class CrossChannelCorrelationResponse(BaseModel):
    extracted_indicators: dict[str, list[str]]
    matches: list[CrossChannelHit] = Field(default_factory=list)
    total_matches: int
    explanation: str


def extract_correlatable_indicators(text: str) -> dict[str, list[str]]:
    """Extract normalized indicators (URLs, domains, phones, emails, UPI IDs) from submitted content."""
    urls = sorted({u.lower().rstrip(".,)") for u in URL_RE.findall(text)})
    domains: set[str] = set()
    for u in urls:
        parsed = urlparse(u if u.startswith("http") else f"http://{u}")
        if parsed.hostname:
            domains.add(parsed.hostname.lower())

    phones = sorted({re.sub(r"\D", "", m.group(0))[-10:] for m in PHONE_RE.finditer(text)})
    upis = sorted({m.group(0).lower() for m in UPI_ID_RE.finditer(text)})
    all_emails = {m.group(0).lower() for m in EMAIL_RE.finditer(text)}
    emails = sorted(all_emails - set(upis))

    return {
        "urls": urls,
        "domains": sorted(domains),
        "phones": phones,
        "emails": emails,
        "upis": upis,
    }


class CrossChannelService:
    """Queries across a user's saved scans and incidents to detect recurring threat indicators."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def correlate_for_user(
        self,
        user: User,
        text: str,
        exclude_record_id: uuid.UUID | None = None,
    ) -> CrossChannelCorrelationResponse:
        extracted = extract_correlatable_indicators(text)
        flat_checks: list[tuple[str, str]] = []
        for kind in ("urls", "domains", "phones", "emails", "upis"):
            for val in extracted[kind]:
                flat_checks.append((kind, val))

        if not flat_checks:
            return CrossChannelCorrelationResponse(
                extracted_indicators=extracted,
                matches=[],
                total_matches=0,
                explanation="No URLs, domains, phone numbers, emails, or UPI IDs were extracted for cross-channel matching.",
            )

        matches: list[CrossChannelHit] = []
        seen_keys: set[tuple[str, str, str]] = set()

        def _record_if_matched(
            channel: str,
            rec_id: uuid.UUID,
            haystack: str,
            summary: str,
            risk_cat: str | None,
            created_at: datetime,
        ) -> None:
            if exclude_record_id and rec_id == exclude_record_id:
                return
            lower_hay = haystack.lower()
            for ind_type, ind_val in flat_checks:
                if ind_val and ind_val in lower_hay:
                    key = (channel, str(rec_id), ind_val)
                    if key not in seen_keys:
                        seen_keys.add(key)
                        matches.append(
                            CrossChannelHit(
                                channel=channel,
                                record_id=str(rec_id),
                                matched_indicator_type=ind_type,
                                matched_indicator_value=ind_val,
                                summary=summary[:140],
                                risk_category=risk_cat,
                                created_at=created_at,
                            )
                        )

        # 1. Message Intelligence scans
        msg_rows = self.db.execute(
            select(MessageScan).where(MessageScan.user_id == user.id)
        ).scalars().all()
        for r in msg_rows:
            _record_if_matched(
                "Message Intelligence",
                r.id,
                f"{r.original_message} {r.sender_information or ''}",
                r.original_message,
                r.risk_category,
                r.created_at,
            )

        # 2. URL Intelligence scans
        url_rows = self.db.execute(
            select(URLScan).where(URLScan.user_id == user.id)
        ).scalars().all()
        for r in url_rows:
            _record_if_matched(
                "URL Checker",
                r.id,
                f"{r.submitted_url} {r.normalized_url} {r.hostname}",
                r.submitted_url,
                r.risk_category,
                r.created_at,
            )

        # 3. QR & Payment scans
        qr_rows = self.db.execute(
            select(QRScan).where(QRScan.user_id == user.id)
        ).scalars().all()
        for r in qr_rows:
            _record_if_matched(
                "QR & Payment",
                r.id,
                r.decoded_payload,
                r.decoded_payload,
                r.risk_category,
                r.created_at,
            )

        # 4. Job & Loan scans
        job_rows = self.db.execute(
            select(JobAnalysis).where(JobAnalysis.user_id == user.id)
        ).scalars().all()
        for r in job_rows:
            _record_if_matched(
                "Job Scam Checker",
                r.id,
                f"{r.offer_text} {r.recruiter_email or ''} {r.website or ''}",
                r.offer_text,
                r.risk_category,
                r.created_at,
            )

        loan_rows = self.db.execute(
            select(LoanAnalysis).where(LoanAnalysis.user_id == user.id)
        ).scalars().all()
        for r in loan_rows:
            _record_if_matched(
                "Loan Scam Checker",
                r.id,
                f"{r.offer_text} {r.app_or_website or ''}",
                r.offer_text,
                r.risk_category,
                r.created_at,
            )

        # 5. Scam Journey Evidence
        ev_rows = self.db.execute(
            select(IncidentEvidence).where(IncidentEvidence.user_id == user.id)
        ).scalars().all()
        for r in ev_rows:
            _record_if_matched(
                "Scam Journey Evidence",
                r.incident_id,
                r.raw_value,
                f"{r.label}: {r.raw_value}",
                None,
                r.created_at,
            )

        matches.sort(key=lambda m: m.created_at, reverse=True)
        explanation = (
            f"Found {len(matches)} verified cross-channel match(es) across your saved analyses sharing identical indicators."
            if matches
            else "No matching indicators were found in your other saved scans or incidents."
        )
        return CrossChannelCorrelationResponse(
            extracted_indicators=extracted,
            matches=matches,
            total_matches=len(matches),
            explanation=explanation,
        )
