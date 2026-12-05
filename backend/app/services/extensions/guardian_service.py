"""Guardian confirmation workflows, Digital Arrest mode, Pause-Before-Paying & Caller Reputation checks."""

from datetime import datetime, timezone
import re
import secrets
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.ecosystem import Notification, TrustedContact
from app.models.extensions import GuardianConfirmationRequest, ThreatIndicator
from app.models.user import User
from app.services.email_service import email_service
from app.utils.exceptions import AppError, NotFoundError, ValidationAppError


PAUSE_BEFORE_PAYING_CHECKLIST = [
    {"id": "no_pin_to_receive", "text": "You NEVER need to enter a UPI PIN or scan a QR code to receive money or a refund."},
    {"id": "no_verify_transfer", "text": "No legitimate courier, bank, or recruiter demands a small 'verification/registration' transfer."},
    {"id": "check_app_directly", "text": "Open your bank/UPI app independently rather than tapping links inside SMS or WhatsApp."},
    {"id": "call_known_number", "text": "For urgent family/boss payment requests, call their previously saved trusted number first."},
]

DIGITAL_ARREST_FLOW = {
    "title": "Digital Arrest Protection Protocol (India)",
    "core_fact": "Indian Police, CBI, ED, NCB, and Customs NEVER arrest citizens over WhatsApp/Skype video or demand money into 'RBI escrow/clearance accounts'.",
    "steps": [
        "1. Disconnect the video/voice call immediately—scammers rely on keeping you isolated on camera.",
        "2. Do NOT transfer funds, share Aadhaar/PAN/bank balances, or install AnyDesk/TeamViewer.",
        "3. Call a trusted family member right now using another phone or messaging thread.",
        "4. Independently verify with your local police station or report the caller at 1930 / cybercrime.gov.in / Sanchar Saathi Chakshu.",
    ],
    "official_helplines": [
        {"name": "Cyber Crime Helpline", "contact": "1930"},
        {"name": "National Portal", "contact": "https://cybercrime.gov.in/"},
        {"name": "Sanchar Saathi Chakshu", "contact": "https://sancharsaathi.gov.in/"},
    ],
}


class GuardianAndSafetyFlowService:
    """Manages consent-based Guardian Confirmations, Digital Arrest Mode & lawful caller checks."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()

    def create_confirmation_request(
        self,
        user: User,
        contact_id: uuid.UUID,
        scenario_title: str,
        risk_level: str,
        amount_at_risk: str | None = None,
    ) -> dict:
        if not self.settings.FEATURE_GUARDIAN_ALERTS:
            raise AppError("Guardian confirmation workflows are currently disabled.", status_code=503)

        contact = self.db.execute(
            select(TrustedContact).where(
                TrustedContact.id == contact_id,
                TrustedContact.user_id == user.id,
            )
        ).scalar_one_or_none()
        if contact is None:
            raise NotFoundError("Trusted contact not found.")
        if contact.status != "ACCEPTED":
            raise ValidationAppError("Trusted contact must accept consent before receiving confirmation requests.")

        code = f"{secrets.randbelow(900000) + 100000}"
        row = GuardianConfirmationRequest(
            user_id=user.id,
            contact_id=contact.id,
            scenario_title=scenario_title.strip(),
            risk_level=risk_level.strip(),
            amount_at_risk=amount_at_risk.strip() if amount_at_risk else None,
            confirmation_code=code,
            status="PENDING",
        )
        self.db.add(row)
        self.db.add(
            Notification(
                user_id=user.id,
                title=f"Guardian Check Requested: {row.scenario_title[:80]}",
                body=f"Waiting for trusted guardian confirmation from {contact.contact_name} before proceeding.",
                category="family",
            )
        )
        self.db.commit()
        self.db.refresh(row)

        delivery_detail = "Notification created"
        try:
            res = email_service.send_notification_email(
                recipient=contact.contact_email,
                full_name=contact.contact_name,
                title=f"URGENT Family Safety Check for {user.full_name}",
                message=(
                    f"{user.full_name} paused a potentially risky action ('{row.scenario_title}') "
                    f"and requested a safety check from you.\n"
                    f"Risk Assessment: {row.risk_level}\n"
                    f"Amount Mentioned: {row.amount_at_risk or 'Not specified'}\n"
                    f"Verification Code: {code}\n\n"
                    "Please call them directly to verify before they send any money or share an OTP."
                ),
            )
            delivery_detail = res.detail
        except Exception:
            pass

        return {**self._serialize(row, contact.contact_name), "email_delivery_detail": delivery_detail}

    def list_confirmations(self, user: User) -> list[dict]:
        rows = self.db.execute(
            select(GuardianConfirmationRequest, TrustedContact.contact_name)
            .join(TrustedContact, GuardianConfirmationRequest.contact_id == TrustedContact.id)
            .where(GuardianConfirmationRequest.user_id == user.id)
            .order_by(GuardianConfirmationRequest.created_at.desc())
        ).all()
        return [self._serialize(req, name) for req, name in rows]

    def respond_confirmation(
        self,
        request_id: uuid.UUID,
        user: User,
        decision: str,
        note: str | None = None,
    ) -> dict:
        if decision not in {"CONFIRMED_SAFE", "BLOCKED_SCAM"}:
            raise ValidationAppError("Decision must be CONFIRMED_SAFE or BLOCKED_SCAM.")
        row = self.db.execute(
            select(GuardianConfirmationRequest).where(
                GuardianConfirmationRequest.id == request_id,
                GuardianConfirmationRequest.user_id == user.id,
            )
        ).scalar_one_or_none()
        if row is None:
            raise NotFoundError("Guardian confirmation request not found.")
        row.status = decision
        row.decision_note = note.strip() if note else None
        row.responded_at = datetime.now(timezone.utc)
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        contact = self.db.get(TrustedContact, row.contact_id)
        return self._serialize(row, contact.contact_name if contact else "Trusted Contact")

    def check_caller_number(self, phone_number: str) -> dict:
        """Structural + lawful ThreatIndicator lookup for phone numbers (never fakes live telecom tracing)."""
        cleaned = re.sub(r"[\s()-]", "", phone_number.strip())
        normalized = cleaned[-10:] if re.match(r"^(?:\+?91)?[6-9]\d{9}$", cleaned) else cleaned

        signals: list[str] = []
        score = 15
        if cleaned.startswith("+") and not cleaned.startswith("+91"):
            signals.append("International country code (+non-91) calling about Indian banks/police/parcels is a common spoofing signal.")
            score += 45
        if cleaned.startswith("140"):
            signals.append("140-series Indian telemarketing prefix detected (not a personal or police officer line).")
            score += 20
        if len(re.sub(r"\D", "", cleaned)) < 7:
            signals.append("Shortened or incomplete phone string.")
            score += 15

        indicator = self.db.execute(
            select(ThreatIndicator).where(ThreatIndicator.indicator_value == normalized)
        ).scalar_one_or_none()

        matched_verified = False
        if indicator is not None and indicator.verified:
            matched_verified = True
            score = max(score, min(95, int(round(indicator.decayed_score))))
            signals.append(
                f"Matched verified threat indicator (reports: {indicator.report_count}, "
                f"reputation score: {round(indicator.decayed_score, 1)})."
            )
        elif indicator is not None:
            signals.append(
                "Unverified community report exists for this number—not treated as confirmed fraud without analyst validation."
            )

        risk = "HIGH RISK" if score >= 60 else "SUSPICIOUS INDICATORS FOUND" if score >= 30 else "NO KNOWN RED FLAGS YET — STAY CAUTIOUS"
        return {
            "submitted_number": phone_number,
            "normalized": normalized,
            "risk_category": risk,
            "risk_score": score,
            "matched_verified_threat_feed": matched_verified,
            "signals": signals or ["No verified scam reports found locally; always verify unexpected callers via official numbers."],
            "limitations": [
                "SafeSphere AI checks only local verified threat indicators and structural numbering patterns—it does not intercept calls or query private telecom subscriber databases.",
            ],
        }

    @staticmethod
    def _serialize(row: GuardianConfirmationRequest, contact_name: str) -> dict:
        return {
            "id": str(row.id),
            "contact_id": str(row.contact_id),
            "contact_name": contact_name,
            "scenario_title": row.scenario_title,
            "risk_level": row.risk_level,
            "amount_at_risk": row.amount_at_risk,
            "confirmation_code": row.confirmation_code,
            "status": row.status,
            "decision_note": row.decision_note,
            "created_at": row.created_at.isoformat(),
            "responded_at": row.responded_at.isoformat() if row.responded_at else None,
        }
