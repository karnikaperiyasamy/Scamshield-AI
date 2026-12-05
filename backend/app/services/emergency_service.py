"""Scam Emergency Response, Recovery Cases, Identity Theft & PDF Report Generator (Modules 15, 16, 17, 24, 26)."""

from datetime import datetime, timezone
import io
import uuid

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.analyzers import EmergencyCase, RecoveryTask
from app.models.ecosystem import Notification, TrustedContact
from app.models.user import User
from app.schemas.analyzers import (
    EmergencyCaseCreateRequest,
    EmergencyCaseResponse,
    EmergencyCaseUpdateRequest,
)
from app.services.email_service import email_service
from app.utils.exceptions import NotFoundError

SCENARIO_CHECKLISTS: dict[str, list[tuple[str, str]]] = {
    "money_transferred": [
        ("Stop all further payments and block the recipient on messaging apps", "immediate"),
        ("Call your bank/UPI provider's official fraud helpline immediately to report the unauthorized/fraud transaction", "bank"),
        ("Call National Cyber Crime Helpline 1930 in India and file at https://cybercrime.gov.in/", "reporting"),
        ("Save UTR numbers, transaction receipts, chat screenshots, and caller phone numbers", "evidence"),
        ("Beware of 'recovery agents' on social media promising guaranteed fund recovery for a fee", "prevention"),
    ],
    "otp_shared": [
        ("Immediately change your banking, UPI, and email passwords from a trusted device", "account"),
        ("Lock/freeze affected debit/credit cards via your official bank app", "bank"),
        ("Check recent transactions and revoke unfamiliar active login sessions", "account"),
        ("Enable multi-factor authentication (MFA) on email and financial accounts", "security"),
    ],
    "remote_access_installed": [
        ("Disconnect Wi-Fi and mobile data immediately if an attacker is controlling your device", "immediate"),
        ("Uninstall remote-access apps (AnyDesk, TeamViewer, QuickSupport, RustDesk) and unknown APKs", "device"),
        ("Contact your bank immediately if any banking/UPI app was opened while sharing screen", "bank"),
        ("Change banking and email passwords from a separate clean device", "account"),
    ],
    "identity_document_shared": [
        ("Lock your Aadhaar biometrics via UIDAI mAadhaar / myAadhaar portal if Aadhaar details were shared", "identity"),
        ("Monitor your credit report/PAN activity and bank accounts for unauthorized loan or SIM activity", "identity"),
        ("Report suspected misuse at https://cybercrime.gov.in/ and preserve chat evidence", "reporting"),
    ],
}

DEFAULT_EMERGENCY_TASKS = [
    ("Stop interacting with the suspected scammer and block further transfers", "immediate"),
    ("Preserve screenshots, URLs, phone numbers, and payment UTR details", "evidence"),
    ("Report incident on https://cybercrime.gov.in/ or call 1930 (India financial cyber fraud)", "reporting"),
    ("Secure compromised passwords and review active sessions", "account"),
]


class EmergencyService:
    """Manages emergency cases, scenario checklists, recovery tasks, and PDF evidence reports."""

    def __init__(self, db: Session | None = None) -> None:
        self.db = db

    def get_scenario_guidance(self, scenario: str) -> dict:
        tasks = SCENARIO_CHECKLISTS.get(scenario, DEFAULT_EMERGENCY_TASKS)
        return {
            "scenario": scenario,
            "steps": [{"title": t, "category": c} for t, c in tasks],
            "official_india_resources": [
                {"name": "Cyber Financial Fraud Helpline", "contact": "1930", "url": "https://cybercrime.gov.in/"},
                {"name": "Sanchar Saathi (Chakshu / CEIR)", "contact": "Portal", "url": "https://sancharsaathi.gov.in/"},
            ],
            "disclaimer": "SafeSphere AI provides structured guidance only. It cannot automatically freeze bank accounts, recover money, or file official police FIRs on your behalf.",
        }

    def create_case(self, payload: EmergencyCaseCreateRequest, user: User) -> EmergencyCaseResponse:
        assert self.db is not None
        case = EmergencyCase(
            user_id=user.id,
            title=payload.title,
            scenario=payload.scenario,
            status="ACTION_REQUIRED",
            summary=payload.summary,
            amount_lost=payload.amount_lost,
        )
        self.db.add(case)
        self.db.flush()

        task_titles: list[str] = []
        for title, cat in SCENARIO_CHECKLISTS.get(payload.scenario, DEFAULT_EMERGENCY_TASKS):
            self.db.add(RecoveryTask(case_id=case.id, title=title, category=cat, is_completed=False))
            task_titles.append(title)

        self.db.add(
            Notification(
                user_id=user.id,
                title=f"Emergency Case Opened: {case.title[:100]}",
                body="Follow your containment checklist, call 1930 in India if funds were transferred, and download your evidence PDF.",
                category="emergency",
            )
        )
        self.db.commit()

        try:
            email_service.send_emergency_case_email(
                recipient=user.email,
                full_name=user.full_name,
                case_title=case.title,
                scenario=case.scenario,
                checklist_items=task_titles,
            )
            consented_contacts = self.db.execute(
                select(TrustedContact).where(
                    TrustedContact.user_id == user.id,
                    TrustedContact.status == "ACCEPTED",
                    TrustedContact.share_incident_summary.is_(True),
                )
            ).scalars().all()
            for contact in consented_contacts:
                email_service.send_notification_email(
                    recipient=contact.contact_email,
                    full_name=contact.contact_name,
                    title=f"Emergency Support Alert from {user.full_name}",
                    message=(
                        f"{user.full_name} opened an emergency response case ('{case.title}') on SafeSphere AI. "
                        "Please reach out to support them safely. Private message/file evidence is never automatically shared."
                    ),
                )
        except Exception:
            pass

        return self.get_case(case.id, user)

    def list_cases(self, user: User) -> list[EmergencyCaseResponse]:
        assert self.db is not None
        stmt = (
            select(EmergencyCase)
            .options(selectinload(EmergencyCase.tasks))
            .where(EmergencyCase.user_id == user.id)
            .order_by(EmergencyCase.updated_at.desc())
        )
        rows = self.db.execute(stmt).scalars().all()
        return [EmergencyCaseResponse.model_validate(r) for r in rows]

    def get_case(self, case_id: uuid.UUID, user: User) -> EmergencyCaseResponse:
        assert self.db is not None
        stmt = (
            select(EmergencyCase)
            .options(selectinload(EmergencyCase.tasks))
            .where(EmergencyCase.id == case_id, EmergencyCase.user_id == user.id)
        )
        row = self.db.execute(stmt).scalar_one_or_none()
        if row is None:
            raise NotFoundError("Emergency case not found.")
        return EmergencyCaseResponse.model_validate(row)

    def update_case(
        self, case_id: uuid.UUID, payload: EmergencyCaseUpdateRequest, user: User
    ) -> EmergencyCaseResponse:
        assert self.db is not None
        stmt = select(EmergencyCase).where(EmergencyCase.id == case_id, EmergencyCase.user_id == user.id)
        row = self.db.execute(stmt).scalar_one_or_none()
        if row is None:
            raise NotFoundError("Emergency case not found.")
        if payload.status is not None:
            row.status = payload.status
        if payload.notes is not None:
            row.notes = payload.notes
        self.db.add(row)
        self.db.commit()
        return self.get_case(case_id, user)

    def toggle_task(self, case_id: uuid.UUID, task_id: uuid.UUID, user: User) -> EmergencyCaseResponse:
        assert self.db is not None
        case = self.db.execute(
            select(EmergencyCase).where(EmergencyCase.id == case_id, EmergencyCase.user_id == user.id)
        ).scalar_one_or_none()
        if case is None:
            raise NotFoundError("Emergency case not found.")

        task = self.db.execute(
            select(RecoveryTask).where(RecoveryTask.id == task_id, RecoveryTask.case_id == case.id)
        ).scalar_one_or_none()
        if task is None:
            raise NotFoundError("Recovery task not found.")

        task.is_completed = not task.is_completed
        task.completed_at = datetime.now(timezone.utc) if task.is_completed else None
        self.db.add(task)
        self.db.commit()
        return self.get_case(case_id, user)

    def delete_case(self, case_id: uuid.UUID, user: User) -> None:
        assert self.db is not None
        row = self.db.execute(
            select(EmergencyCase).where(EmergencyCase.id == case_id, EmergencyCase.user_id == user.id)
        ).scalar_one_or_none()
        if row is None:
            raise NotFoundError("Emergency case not found.")
        self.db.delete(row)
        self.db.commit()

    def generate_case_pdf(self, case_id: uuid.UUID, user: User) -> bytes:
        """Render a structured downloadable PDF cybercrime evidence & action summary."""
        case = self.get_case(case_id, user)
        buffer = io.BytesIO()
        pdf = canvas.Canvas(buffer, pagesize=A4)
        width, height = A4
        y = height - 50

        pdf.setFont("Helvetica-Bold", 15)
        pdf.drawString(40, y, "SafeSphere AI — User Incident & Evidence Summary Report")
        y -= 22

        pdf.setFont("Helvetica", 10)
        lines = [
            f"Case Title: {case.title}",
            f"Scenario: {case.scenario} | Case Status: {case.status}",
            f"Reported Amount: {case.amount_lost or 'Not specified'}",
            f"Created: {case.created_at.isoformat()}",
            "",
            "Incident Summary (User-Submitted):",
            case.summary[:500],
            "",
            "Recovery & Reporting Checklist:",
        ]
        for line in lines:
            pdf.drawString(40, y, line[:95])
            y -= 15
            if y < 80:
                pdf.showPage()
                y = height - 50

        for task in case.tasks:
            status_mark = "[DONE]" if task.is_completed else "[TODO]"
            pdf.drawString(48, y, f"{status_mark} {task.title[:85]}")
            y -= 14
            if y < 80:
                pdf.showPage()
                y = height - 50

        y -= 10
        pdf.setFont("Helvetica-Oblique", 9)
        pdf.drawString(
            40,
            max(40, y),
            "Disclaimer: User-organized summary for personal reference/reporting. Not an official FIR.",
        )
        pdf.save()
        return buffer.getvalue()
