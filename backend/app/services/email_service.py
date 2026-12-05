"""Email delivery service supporting Gmail/SMTP and explicit development outbox mode."""

from dataclasses import dataclass
from datetime import datetime, timezone
from email.message import EmailMessage
import json
import logging
from pathlib import Path
import smtplib

from app.core.config import get_settings

logger = logging.getLogger("safesphere")

SYNTHETIC_TEST_DOMAINS = (
    ".example",
    ".example.com",
    ".example.org",
    ".example.net",
    "example.com",
    "example.org",
    "example.net",
    ".test",
    ".invalid",
    ".local",
)


@dataclass
class EmailDeliveryResult:
    """Explicit result of attempting email delivery."""

    delivered: bool
    mode: str
    detail: str
    outbox_path: str | None = None


def _is_synthetic_test_recipient(recipient: str) -> bool:
    domain = recipient.rsplit("@", 1)[-1].lower().strip()
    return any(domain == suffix.lstrip(".") or domain.endswith(suffix) for suffix in SYNTHETIC_TEST_DOMAINS)


class EmailService:
    """Handles verification, security alerts, threat notifications, and family emails transparently."""

    def __init__(self) -> None:
        self._dev_outbox_dir = Path("dev_outbox")

    def send_verification_email(
        self,
        recipient: str,
        full_name: str,
        raw_token: str,
        otp_code: str | None = None,
    ) -> EmailDeliveryResult:
        settings = get_settings()
        verify_url = f"{settings.FRONTEND_ORIGIN}/verify-email?token={raw_token}"
        otp_block = (
            f"\nYour 6-digit Verification OTP Code: {otp_code}\n"
            f"(You can enter this OTP code directly on {settings.FRONTEND_ORIGIN}/verify-email)\n\n"
            if otp_code
            else "\n"
        )
        subject = "Verify your SafeSphere AI email address"
        body = (
            f"Hello {full_name},\n\n"
            "Welcome to SafeSphere AI — Think Smart. Stay Safe.\n"
            f"{otp_block}"
            "Or verify with one click by opening the link below:\n"
            f"{verify_url}\n\n"
            f"This verification expires in {settings.EMAIL_VERIFICATION_EXPIRE_HOURS} hours.\n"
            "If you did not create this account, you can safely ignore this email.\n"
        )
        return self._dispatch(recipient=recipient, subject=subject, body=body, kind="verification")

    def send_password_reset_email(self, recipient: str, full_name: str, raw_token: str) -> EmailDeliveryResult:
        settings = get_settings()
        reset_url = f"{settings.FRONTEND_ORIGIN}/reset-password?token={raw_token}"
        subject = "Reset your SafeSphere AI password"
        body = (
            f"Hello {full_name},\n\n"
            "A password reset was requested for your SafeSphere AI account.\n"
            f"Open this link to choose a new password:\n{reset_url}\n\n"
            f"This link expires in {settings.PASSWORD_RESET_EXPIRE_MINUTES} minutes and can only be used once.\n"
            "If you did not request a password reset, please secure your account or ignore this message.\n"
        )
        return self._dispatch(recipient=recipient, subject=subject, body=body, kind="password_reset")

    def send_security_alert_email(self, recipient: str, full_name: str, event_title: str, detail: str) -> EmailDeliveryResult:
        subject = f"SafeSphere AI Security Alert: {event_title}"
        body = (
            f"Hello {full_name},\n\n"
            f"A security event occurred on your SafeSphere AI account:\n"
            f"- Event: {event_title}\n"
            f"- Details: {detail}\n"
            f"- Time (UTC): {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}\n\n"
            "If you did not initiate this action, please reset your password immediately and review your active sessions.\n"
        )
        return self._dispatch(recipient=recipient, subject=subject, body=body, kind="security_alert")

    def send_high_risk_alert_email(
        self,
        recipient: str,
        full_name: str,
        tool_name: str,
        risk_category: str,
        summary: str,
        recommended_actions: list[str] | None = None,
    ) -> EmailDeliveryResult:
        actions_text = "\n".join(f"- {a}" for a in (recommended_actions or [])[:4]) or "- Verify directly through official bank or government channels."
        subject = f"SafeSphere AI Threat Alert ({risk_category}) — {tool_name}"
        body = (
            f"Hello {full_name},\n\n"
            f"SafeSphere AI detected elevated risk indicators in your recent {tool_name} check:\n"
            f"- Assessment: {risk_category}\n"
            f"- Summary: {summary}\n\n"
            f"Recommended Next Steps:\n{actions_text}\n\n"
            "Need immediate cyber fraud support in India? Call 1930 or visit https://cybercrime.gov.in/\n"
            "Note: Automated analysis never guarantees 100% accuracy.\n"
        )
        return self._dispatch(recipient=recipient, subject=subject, body=body, kind="threat_alert")

    def send_family_invitation_email(
        self,
        recipient: str,
        contact_name: str,
        inviter_name: str,
        relationship_label: str,
    ) -> EmailDeliveryResult:
        settings = get_settings()
        subject = f"{inviter_name} invited you as a SafeSphere AI Trusted Contact"
        body = (
            f"Hello {contact_name},\n\n"
            f"{inviter_name} added you as a trusted contact ({relationship_label}) on SafeSphere AI.\n"
            "When consented, trusted contacts can receive important high-risk scam warnings or emergency support alerts—without sharing private messages or scans.\n\n"
            f"Visit SafeSphere AI Safety Center: {settings.FRONTEND_ORIGIN}/protection\n"
        )
        return self._dispatch(recipient=recipient, subject=subject, body=body, kind="family_invitation")

    def send_emergency_case_email(
        self,
        recipient: str,
        full_name: str,
        case_title: str,
        scenario: str,
        checklist_items: list[str],
    ) -> EmailDeliveryResult:
        settings = get_settings()
        steps_text = "\n".join(f"- {item}" for item in checklist_items[:6])
        subject = f"SafeSphere AI Emergency Action Plan: {case_title}"
        body = (
            f"Hello {full_name},\n\n"
            f"Your SafeSphere AI emergency response checklist for '{case_title}' ({scenario}) is active:\n\n"
            f"{steps_text}\n\n"
            "Official India Reporting Channels:\n"
            "- Financial Cyber Fraud Helpline: 1930\n"
            "- National Cyber Crime Reporting Portal: https://cybercrime.gov.in/\n"
            "- Sanchar Saathi: https://sancharsaathi.gov.in/\n\n"
            f"Manage your checklist & download your evidence summary PDF: {settings.FRONTEND_ORIGIN}/emergency\n"
        )
        return self._dispatch(recipient=recipient, subject=subject, body=body, kind="emergency_case")

    def send_notification_email(
        self,
        recipient: str,
        full_name: str,
        title: str,
        message: str,
    ) -> EmailDeliveryResult:
        subject = f"SafeSphere AI Notification: {title}"
        body = f"Hello {full_name},\n\n{message}\n\n— SafeSphere AI Security Notifications\n"
        return self._dispatch(recipient=recipient, subject=subject, body=body, kind="notification")

    def _dispatch(self, recipient: str, subject: str, body: str, kind: str) -> EmailDeliveryResult:
        settings = get_settings()

        if settings.EMAIL_MODE == "smtp" and not _is_synthetic_test_recipient(recipient):
            if not settings.SMTP_HOST:
                logger.warning("Email mode set to smtp but SMTP_HOST is not configured.")
                return EmailDeliveryResult(
                    delivered=False,
                    mode="smtp_unconfigured",
                    detail="SMTP server is not configured; email was not sent.",
                )
            try:
                msg = EmailMessage()
                msg["Subject"] = subject
                msg["From"] = f"SafeSphere AI <{settings.SMTP_FROM_EMAIL}>"
                msg["To"] = recipient
                msg.set_content(body)

                with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=12) as smtp:
                    smtp.ehlo()
                    if settings.SMTP_USE_TLS:
                        smtp.starttls()
                        smtp.ehlo()
                    if settings.SMTP_USERNAME:
                        smtp.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                    smtp.send_message(msg)

                logger.info("Sent %s email via SMTP.", kind)
                return EmailDeliveryResult(
                    delivered=True,
                    mode="smtp",
                    detail="Email sent via configured SMTP server.",
                )
            except Exception as exc:
                logger.error("SMTP delivery failed for %s email: %s", kind, type(exc).__name__)
                return EmailDeliveryResult(
                    delivered=False,
                    mode="smtp_failed",
                    detail="SMTP delivery failed.",
                )

        if settings.APP_ENV == "production":
            logger.error("EMAIL_MODE=dev_outbox is disallowed in production.")
            return EmailDeliveryResult(
                delivered=False,
                mode="disabled_in_production",
                detail="External email delivery is not configured for production.",
            )

        self._dev_outbox_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        safe_recipient = recipient.replace("@", "_at_").replace(".", "_")
        outbox_file = self._dev_outbox_dir / f"{timestamp}_{kind}_{safe_recipient}.json"
        outbox_file.write_text(
            json.dumps(
                {
                    "kind": kind,
                    "recipient": recipient,
                    "subject": subject,
                    "body": body,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "note": "Local outbox preview (SMTP skipped for dev_outbox or synthetic test domain).",
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        mode_name = "test_domain_outbox" if settings.EMAIL_MODE == "smtp" else "dev_outbox"
        logger.info("Stored %s email in %s.", kind, mode_name)
        return EmailDeliveryResult(
            delivered=False,
            mode=mode_name,
            detail="Stored locally for development/testing.",
            outbox_path=str(outbox_file),
        )


email_service = EmailService()
