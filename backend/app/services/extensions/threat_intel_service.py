"""Verified Threat Intelligence lookup, community decay scoring, duplicate guard, and safe domain cert info."""

from datetime import datetime, timedelta, timezone
import math
import socket
import ssl
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.extensions import ThreatIndicator
from app.services.url_analysis_service import check_ssrf_safety
from app.utils.exceptions import AppError, ValidationAppError


def compute_time_decayed_score(base_score: int, last_seen: datetime, half_life_days: float = 30.0) -> float:
    now = datetime.now(timezone.utc)
    if last_seen.tzinfo is None:
        last_seen = last_seen.replace(tzinfo=timezone.utc)
    age_days = max(0.0, (now - last_seen).total_seconds() / 86400.0)
    decay_factor = math.exp(-age_days / half_life_days)
    return round(max(1.0, base_score * decay_factor), 2)


class ThreatIntelService:
    """Manages ThreatIndicator reputation, duplicate check, decay, and SSRF-safe domain TLS checks."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()

    def _require_enabled(self) -> None:
        if not self.settings.FEATURE_THREAT_FEED:
            raise AppError("Threat intelligence backbone is currently disabled.", status_code=503)

    def lookup(self, indicator_value: str, check_tls: bool = False) -> dict:
        self._require_enabled()
        cleaned = indicator_value.strip().lower()
        row = self.db.execute(
            select(ThreatIndicator).where(ThreatIndicator.indicator_value == cleaned)
        ).scalar_one_or_none()

        tls_info = None
        if check_tls and ("." in cleaned or cleaned.startswith("http")):
            tls_info = self._safe_tls_metadata(cleaned)

        if row is None:
            return {
                "indicator_value": cleaned,
                "found": False,
                "verified": False,
                "source": "none",
                "decayed_reputation_score": 0.0,
                "report_count": 0,
                "status_note": "No threat intelligence records match this indicator yet.",
                "tls_certificate": tls_info,
            }

        decayed = compute_time_decayed_score(row.base_score, row.last_seen_at)
        row.decayed_score = decayed
        self.db.add(row)
        self.db.commit()

        return {
            "indicator_value": row.indicator_value,
            "indicator_type": row.indicator_type,
            "found": True,
            "verified": row.verified,
            "source": row.source,
            "base_score": row.base_score,
            "decayed_reputation_score": decayed,
            "report_count": row.report_count,
            "first_seen_at": row.first_seen_at.isoformat(),
            "last_seen_at": row.last_seen_at.isoformat(),
            "status_note": (
                "Verified threat indicator active in intelligence feed."
                if row.verified
                else "Unverified submission—held at lower confidence until analyst moderation."
            ),
            "tls_certificate": tls_info,
        }

    def ingest_indicator(
        self,
        indicator_value: str,
        indicator_type: str,
        source: str = "community_weighted",
        base_score: int = 50,
        verified: bool = False,
    ) -> dict:
        """Add or deduplicate an indicator without allowing unverified reports to override verified truth."""
        self._require_enabled()
        cleaned = indicator_value.strip().lower()
        if len(cleaned) < 3:
            raise ValidationAppError("Indicator value is too short.")

        now = datetime.now(timezone.utc)
        existing = self.db.execute(
            select(ThreatIndicator).where(ThreatIndicator.indicator_value == cleaned)
        ).scalar_one_or_none()

        if existing is not None:
            existing.report_count += 1
            existing.last_seen_at = now
            if verified:
                existing.verified = True
                existing.source = source
                existing.base_score = max(existing.base_score, base_score)
            existing.decayed_score = compute_time_decayed_score(existing.base_score, now)
            self.db.add(existing)
            self.db.commit()
            self.db.refresh(existing)
            return {
                "duplicate_detected": True,
                "id": str(existing.id),
                "indicator_value": existing.indicator_value,
                "verified": existing.verified,
                "report_count": existing.report_count,
                "decayed_reputation_score": existing.decayed_score,
            }

        row = ThreatIndicator(
            indicator_value=cleaned,
            indicator_type=indicator_type,
            source=source if verified else "community_weighted",
            base_score=base_score if verified else min(45, base_score),
            decayed_score=float(base_score if verified else min(45, base_score)),
            report_count=1,
            verified=verified,
            expires_at=now + timedelta(days=90),
        )
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return {
            "duplicate_detected": False,
            "id": str(row.id),
            "indicator_value": row.indicator_value,
            "verified": row.verified,
            "report_count": row.report_count,
            "decayed_reputation_score": row.decayed_score,
        }

    @staticmethod
    def _safe_tls_metadata(raw_domain_or_url: str) -> dict:
        normalized = raw_domain_or_url if raw_domain_or_url.startswith("http") else f"https://{raw_domain_or_url}"
        parsed = urlparse(normalized)
        blocked, reason = check_ssrf_safety(parsed, check_dns=True)
        if blocked or not parsed.hostname:
            return {"checked": False, "status": "blocked_ssrf_policy", "detail": reason or "Restricted target"}

        host = parsed.hostname
        try:
            ctx = ssl.create_default_context()
            with socket.create_connection((host, 443), timeout=3.0) as sock:
                with ctx.wrap_socket(sock, server_hostname=host) as ssock:
                    cert = ssock.getpeercert()
            issuer = dict(x[0] for x in cert.get("issuer", ())) if cert else {}
            return {
                "checked": True,
                "host": host,
                "issuer_org": issuer.get("organizationName") or issuer.get("commonName"),
                "not_after": cert.get("notAfter") if cert else None,
                "note": "HTTPS certificate existence alone never proves a website is not a phishing scam.",
            }
        except Exception as exc:
            return {"checked": False, "host": host, "status": f"tls_unavailable ({type(exc).__name__})"}
