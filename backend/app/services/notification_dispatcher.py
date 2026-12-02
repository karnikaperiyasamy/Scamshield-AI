"""Centralized real-time PostgreSQL notification + SMTP email alert dispatcher."""

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ecosystem import Notification, TrustedContact
from app.models.user import User
from app.services.email_service import email_service

logger = logging.getLogger("scamshield")


def create_notification_and_email(
    db: Session,
    user: User,
    title: str,
    body: str,
    category: str = "security",
    send_email: bool = True,
) -> None:
    """Persist an in-app notification row and optionally dispatch a real email alert."""
    try:
        db.add(
            Notification(
                user_id=user.id,
                title=title[:160],
                body=body[:2000],
                category=category,
            )
        )
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.warning("Could not persist notification row: %s", type(exc).__name__)

    if send_email:
        try:
            email_service.send_notification_email(
                recipient=user.email,
                full_name=user.full_name,
                title=title,
                message=body,
            )
        except Exception as exc:
            logger.warning("Notification email failed: %s", type(exc).__name__)


def notify_high_risk_event(
    db: Session | None,
    user: User | None,
    tool_name: str,
    risk_category: str,
    summary: str,
    recommended_actions: list[str] | None = None,
) -> None:
    """Record high-risk scan alerts in DB and dispatch real email alerts to user & consented contacts."""
    if db is None or user is None or risk_category != "HIGH RISK":
        return

    safe_summary = summary.strip()[:300]
    try:
        db.add(
            Notification(
                user_id=user.id,
                title=f"High Risk Detected — {tool_name}",
                body=f"{safe_summary} Review official verification steps before taking action.",
                category="threat_alert",
            )
        )
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.warning("Failed saving threat alert notification: %s", type(exc).__name__)

    try:
        email_service.send_high_risk_alert_email(
            recipient=user.email,
            full_name=user.full_name,
            tool_name=tool_name,
            risk_category=risk_category,
            summary=safe_summary,
            recommended_actions=recommended_actions,
        )
    except Exception as exc:
        logger.warning("Failed sending high-risk email to user: %s", type(exc).__name__)

    try:
        consented = db.execute(
            select(TrustedContact).where(
                TrustedContact.user_id == user.id,
                TrustedContact.status == "ACCEPTED",
                TrustedContact.share_high_risk_alerts.is_(True),
            )
        ).scalars().all()
        for contact in consented:
            email_service.send_high_risk_alert_email(
                recipient=contact.contact_email,
                full_name=contact.contact_name,
                tool_name=f"Family Alert ({user.full_name} — {tool_name})",
                risk_category=risk_category,
                summary=(
                    f"{user.full_name}'s recent {tool_name} scan detected high-risk scam indicators. "
                    "Private content is hidden for privacy; please check in with them safely."
                ),
                recommended_actions=[
                    "Call or message your family member directly to confirm they have not shared OTPs or sent money.",
                ],
            )
    except Exception as exc:
        logger.warning("Failed sending family guardian alert emails: %s", type(exc).__name__)
