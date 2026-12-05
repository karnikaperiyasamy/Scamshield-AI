"""Before-You-Act AI contextual safety evaluation service (Module 03)."""

from datetime import datetime, timezone
import re
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.rate_limiter import rate_limiter
from app.models.before_you_act import BeforeYouActAssessment
from app.models.user import User
from app.schemas.safety import (
    BeforeYouActHistoryItem,
    BeforeYouActRequest,
    BeforeYouActResponse,
    OfficialResource,
)
from app.services.ai_service import ai_service
from app.services.notification_dispatcher import notify_high_risk_event
from app.services.rule_engine import analyze_with_rules
from app.utils.exceptions import NotFoundError, RateLimitError

INDIA_OFFICIAL_RESOURCES = [
    OfficialResource(
        name="National Cyber Crime Helpline",
        contact="1930",
        url="https://cybercrime.gov.in/",
        purpose="Report financial cyber fraud immediately and report online scams.",
    ),
    OfficialResource(
        name="Sanchar Saathi (Chakshu / CEIR)",
        contact="Online Portal",
        url="https://sancharsaathi.gov.in/",
        purpose="Report suspected fraud calls/SMS and block lost/stolen mobile handsets.",
    ),
]

SCENARIO_KNOWLEDGE = {
    "otp_or_pin": {
        "base_score": 85,
        "risks": [
            "Sharing an OTP, UPI PIN, ATM PIN, or CVV gives the requester direct authorization to debit funds or hijack your account.",
            "No legitimate bank, merchant, or refund desk needs your PIN or OTP to credit money.",
        ],
        "advice": [
            "Stop immediately and end the call or chat.",
            "If you already shared a code, lock your card/UPI and change your banking password immediately via your official bank app.",
        ],
        "avoid": [
            "Never read out, forward, or enter an OTP or PIN on someone else's instruction.",
            "Do not install any support app so someone can 'check' the OTP.",
        ],
        "verify": [
            "Open your official banking app or call the toll-free number printed on the back of your physical debit/credit card.",
        ],
    },
    "digital_arrest": {
        "base_score": 94,
        "risks": [
            "Law enforcement agencies in India (Police, CBI, ED, NCB, Customs) NEVER conduct 'digital arrests' over WhatsApp/Skype video calls or demand bail/verification deposits.",
            "Claiming a parcel in your name contains illegal items is a classic coercion script.",
        ],
        "advice": [
            "Disconnect the voice/video call immediately and do not stay 'on camera' under pressure.",
            "Inform a trusted family member and verify independently with your local police station if genuinely concerned.",
        ],
        "avoid": [
            "Never transfer money to 'RBI safe accounts' or 'escrow/clearance accounts'.",
            "Do not share Aadhaar, PAN, bank balances, or stay isolated on a video call.",
        ],
        "verify": [
            "Verify any official notice directly at your nearest local police station or report the caller at 1930 / cybercrime.gov.in.",
        ],
    },
    "screen_share_or_app": {
        "base_score": 88,
        "risks": [
            "Remote-access apps (AnyDesk, TeamViewer, QuickSupport, RustDesk) or sideloaded APKs let attackers view OTPs, capture PINs, and initiate unauthorized transfers.",
        ],
        "advice": [
            "Refuse to share your screen or install any app sent over WhatsApp, SMS, or Telegram.",
            "If already installed, disconnect Wi-Fi/mobile data, uninstall the remote-access app, and secure your banking credentials from another trusted device.",
        ],
        "avoid": [
            "Do not grant Accessibility Service, SMS read, or Device Admin permissions to unknown apps.",
            "Do not open banking or UPI apps while screen sharing is active.",
        ],
        "verify": [
            "Use only official apps installed directly from Google Play Store / Apple App Store, verified by publisher name.",
        ],
    },
    "qr_code": {
        "base_score": 86,
        "risks": [
            "Scanning a QR code and entering your UPI PIN ONLY sends money out of your account—it is NEVER required to receive a refund, prize, or OLX/buyer payment.",
        ],
        "advice": [
            "Cancel the transaction and decline any UPI collect/QR request meant to 'receive' money.",
        ],
        "avoid": [
            "Never enter your UPI PIN when someone claims they are sending you money.",
        ],
        "verify": [
            "To receive money via UPI, share only your UPI ID or display your own receive QR—no PIN entry is ever needed.",
        ],
    },
    "payment_request": {
        "base_score": 72,
        "risks": [
            "Requests to pay a small 'verification transfer', 'refundable deposit', 'customs fee', or 'processing charge' are common advance-fee fraud tactics.",
        ],
        "advice": [
            "Pause all payments until the recipient's identity and purpose are verified independently.",
        ],
        "avoid": [
            "Do not send 'test' or 'verification' transfers to unknown personal UPI IDs.",
        ],
        "verify": [
            "Call the person or organization using an independently verified phone number (not the number inside the message).",
        ],
    },
    "job_offer": {
        "base_score": 74,
        "risks": [
            "Legitimate employers do not ask candidates to pay registration, training, interview, or laptop-security fees, nor pay daily cash for liking videos or rating hotels.",
        ],
        "advice": [
            "Verify the company domain, CIN/GST registration, and official careers portal before sharing documents or paying anything.",
        ],
        "avoid": [
            "Do not pay upfront recruitment fees or perform prepaid 'task' deposits on Telegram/WhatsApp.",
        ],
        "verify": [
            "Check the recruiter's official corporate email domain and confirm on the company's official website.",
        ],
    },
    "investment_or_loan": {
        "base_score": 78,
        "risks": [
            "Promises of guaranteed high returns, risk-free trading, or instant no-KYC loans with upfront fees frequently lead to financial loss or contact-list harassment.",
        ],
        "advice": [
            "Verify SEBI registration (for investment advisors/brokers) or RBI NBFC registration (for lenders) before investing or borrowing.",
        ],
        "avoid": [
            "Never pay processing fees in advance for a loan or install unverified APK loan apps.",
        ],
        "verify": [
            "Consult official SEBI/RBI registries directly rather than screenshots sent in chat groups.",
        ],
    },
    "link_or_kyc": {
        "base_score": 76,
        "risks": [
            "Urgent KYC/PAN/SIM suspension links frequently lead to phishing pages designed to capture login credentials, card details, or OTPs.",
        ],
        "advice": [
            "Check the link carefully or scan it with SafeSphere AI's URL Checker before opening.",
        ],
        "avoid": [
            "Do not log into banking or government portals from SMS/WhatsApp shortened links.",
        ],
        "verify": [
            "Open the official bank app or manually type the official website address into your browser.",
        ],
    },
    "identity_document": {
        "base_score": 65,
        "risks": [
            "Sharing Aadhaar, PAN, passport photos, or selfies with unverified individuals exposes you to SIM-swap, loan fraud, and identity impersonation.",
        ],
        "advice": [
            "Share identity documents only through official encrypted portals after verifying the requester's legal authority.",
        ],
        "avoid": [
            "Do not send unmasked Aadhaar copies or KYC selfies over informal messaging apps to unknown contacts.",
        ],
        "verify": [
            "Where Aadhaar sharing is genuinely required, prefer UIDAI Masked Aadhaar / Virtual ID.",
        ],
    },
}


class BeforeYouActService:
    """Evaluates intended user actions and contextual scenarios before money/data loss occurs."""

    def __init__(self, db: Session | None = None) -> None:
        self.db = db
        self.settings = get_settings()

    def evaluate_guest(
        self, payload: BeforeYouActRequest, client_ip: str
    ) -> BeforeYouActResponse:
        allowed, retry_after = rate_limiter.check_and_consume(
            f"guest_bya:{client_ip}",
            self.settings.GUEST_RATE_LIMIT_PER_MINUTE,
            60,
        )
        if not allowed:
            raise RateLimitError(
                "Guest rate limit reached. Please wait briefly or sign in.",
                retry_after=retry_after,
            )
        return self._evaluate(payload)

    def evaluate_for_user(
        self, payload: BeforeYouActRequest, user: User
    ) -> BeforeYouActResponse:
        result = self._evaluate(payload)
        if payload.save_to_history and self.db is not None:
            record = BeforeYouActAssessment(
                user_id=user.id,
                scenario_type=payload.scenario_type,
                user_situation=payload.situation,
                channel=payload.channel,
                amount_involved=payload.amount_involved,
                risk_category=result.risk_category,
                risk_score=result.risk_score,
                confidence=result.confidence,
                evidence_strength=result.evidence_strength,
                identified_risks=result.identified_risks,
                immediate_safety_advice=result.immediate_safety_advice,
                what_not_to_do=result.what_not_to_do,
                safer_verification_steps=result.safer_verification_steps,
                official_resources=[r.model_dump() for r in result.official_resources],
                explanation=result.explanation,
                limitations=result.limitations,
                analysis_method=result.analysis_method,
            )
            self.db.add(record)
            self.db.commit()
            self.db.refresh(record)
            result.assessment_id = record.id
            result.saved_to_history = True
            result.evaluated_at = record.created_at
            notify_high_risk_event(
                db=self.db,
                user=user,
                tool_name="Before-You-Act Safety Advisor",
                risk_category=result.risk_category,
                summary=result.explanation,
                recommended_actions=result.immediate_safety_advice,
            )
        return result

    def list_history(self, user: User, limit: int = 20, offset: int = 0) -> list[BeforeYouActHistoryItem]:
        assert self.db is not None
        stmt = (
            select(BeforeYouActAssessment)
            .where(BeforeYouActAssessment.user_id == user.id)
            .order_by(BeforeYouActAssessment.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        rows = self.db.execute(stmt).scalars().all()
        return [BeforeYouActHistoryItem.model_validate(row) for row in rows]

    def delete_history_item(self, assessment_id: uuid.UUID, user: User) -> None:
        assert self.db is not None
        stmt = select(BeforeYouActAssessment).where(
            BeforeYouActAssessment.id == assessment_id,
            BeforeYouActAssessment.user_id == user.id,
        )
        row = self.db.execute(stmt).scalar_one_or_none()
        if row is None:
            raise NotFoundError("Assessment record not found.")
        self.db.delete(row)
        self.db.commit()

    def _evaluate(self, payload: BeforeYouActRequest) -> BeforeYouActResponse:
        text = payload.situation
        lowered = text.lower()
        rule_result = analyze_with_rules(text, category="Other")

        # Auto-infer strongest matching scenario when user picks 'other' or describes multiple threats
        detected_scenario = payload.scenario_type
        if detected_scenario == "other":
            if re.search(r"\b(digital arrest|cbi|police|customs|parcel seized|ncb)\b", lowered):
                detected_scenario = "digital_arrest"
            elif re.search(r"\b(anydesk|teamviewer|quicksupport|screen[\s-]*shar|install.*apk|remote access)\b", lowered):
                detected_scenario = "screen_share_or_app"
            elif re.search(r"\b(scan.*qr|qr code.*receive|upi pin to receive)\b", lowered):
                detected_scenario = "qr_code"
            elif re.search(r"\b(otp|upi pin|atm pin|cvv|password)\b", lowered):
                detected_scenario = "otp_or_pin"
            elif re.search(r"\b(job|internship|registration fee|training fee|like videos)\b", lowered):
                detected_scenario = "job_offer"
            elif re.search(r"\b(invest|double money|guaranteed profit|loan|processing fee)\b", lowered):
                detected_scenario = "investment_or_loan"
            elif re.search(r"\b(aadhaar|pan card|passport|kyc document)\b", lowered):
                detected_scenario = "identity_document"
            elif re.search(r"\b(pay|transfer|send money|upi|refund)\b", lowered):
                detected_scenario = "payment_request"
            elif re.search(r"https?://|bit\.ly|kyc link|verify link", lowered):
                detected_scenario = "link_or_kyc"

        knowledge = SCENARIO_KNOWLEDGE.get(detected_scenario)
        risks: list[str] = []
        advice: list[str] = []
        avoid: list[str] = []
        verify: list[str] = []

        if knowledge:
            base_score = knowledge["base_score"]
            risks.extend(knowledge["risks"])
            advice.extend(knowledge["advice"])
            avoid.extend(knowledge["avoid"])
            verify.extend(knowledge["verify"])
        else:
            base_score = 20
            risks.append("Unexpected requests involving money, links, or personal details carry fraud risk until verified.")
            advice.append("Pause and verify the request independently before acting.")
            avoid.append("Do not rush because of urgency, secrecy, or reward claims.")
            verify.append("Confirm using an official phone number, website, or trusted contact.")

        for ind in rule_result.indicators:
            msg = f"{ind.title}: {ind.description}"
            if msg not in risks:
                risks.append(msg)

        score = max(base_score, rule_result.rule_score) if knowledge else max(15, rule_result.rule_score)
        score = max(0, min(100, score))

        analysis_method = "rule-based"
        ai_out, _ai_status = ai_service.analyze_before_you_act(
            scenario_type=detected_scenario,
            situation=text,
            channel=payload.channel,
            amount_involved=payload.amount_involved,
        )
        explanation_override: str | None = None
        if ai_out is not None:
            analysis_method = "ai-assisted"
            score = max(score, int(round(0.4 * score + 0.6 * ai_out.risk_score)))
            score = max(0, min(100, score))
            explanation_override = ai_out.explanation.strip()
            for r in ai_out.identified_risks:
                if r not in risks:
                    risks.insert(0, r)
            for a in ai_out.immediate_safety_advice:
                if a not in advice:
                    advice.insert(0, a)
            for av in ai_out.what_not_to_do:
                if av not in avoid:
                    avoid.insert(0, av)
            for v in ai_out.safer_verification_steps:
                if v not in verify:
                    verify.insert(0, v)

        if score >= 65:
            risk_category = "HIGH RISK"
            evidence_strength = "strong"
            confidence = 0.88 if ai_out is None else round(max(0.5, ai_out.confidence), 2)
        elif score >= 30 or rule_result.indicators:
            risk_category = "SUSPICIOUS INDICATORS FOUND"
            evidence_strength = "moderate"
            confidence = 0.74 if ai_out is None else round(max(0.45, ai_out.confidence), 2)
        else:
            risk_category = "NO KNOWN RED FLAGS YET — STAY CAUTIOUS"
            evidence_strength = "weak" if text.strip() else "none"
            confidence = 0.60 if ai_out is None else round(max(0.4, ai_out.confidence), 2)

        summary_bits = [f"Scenario evaluated: {detected_scenario.replace('_', ' ').title()}."]
        if payload.channel:
            summary_bits.append(f"Channel: {payload.channel}.")
        if payload.amount_involved:
            summary_bits.append(f"Amount mentioned: {payload.amount_involved}.")

        explanation = (
            explanation_override
            if explanation_override
            else (
                f"{' '.join(summary_bits)} "
                + (" ".join(risks[:2]) if risks else "Proceed cautiously and verify through official channels.")
            )
        )

        limitations = [
            "Before-You-Act guidance evaluates only the scenario description you provided and cannot verify real-world identity or guarantee safety.",
            "SafeSphere AI never asks for your OTP, UPI PIN, passwords, or bank account credentials.",
        ]

        return BeforeYouActResponse(
            assessment_id=None,
            saved_to_history=False,
            scenario_type=detected_scenario,
            situation_summary=" ".join(summary_bits),
            risk_category=risk_category,
            risk_score=score,
            confidence=confidence,
            evidence_strength=evidence_strength,
            identified_risks=risks[:8],
            immediate_safety_advice=advice[:8],
            what_not_to_do=avoid[:8],
            safer_verification_steps=verify[:6],
            official_resources=INDIA_OFFICIAL_RESOURCES,
            explanation=explanation,
            limitations=limitations,
            analysis_method=analysis_method,
            evaluated_at=datetime.now(timezone.utc),
        )
