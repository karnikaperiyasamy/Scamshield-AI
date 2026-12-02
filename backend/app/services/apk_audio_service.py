"""Safe Static APK Analysis + Voice/Digital-Arrest Call Scenario Analyzer (Modules 07, 10, 11)."""

from datetime import datetime, timezone
import hashlib
import io
import re
import zipfile

from sqlalchemy.orm import Session

from app.models.analyzers import APKAnalysis, AudioAnalysis
from app.models.user import User
from app.schemas.analyzers import APKAnalysisResponse, AudioTranscriptResponse
from app.services.rule_engine import analyze_with_rules
from app.utils.exceptions import ValidationAppError

KNOWN_ANDROID_PERMISSIONS = [
    "android.permission.READ_SMS",
    "android.permission.RECEIVE_SMS",
    "android.permission.SEND_SMS",
    "android.permission.BIND_ACCESSIBILITY_SERVICE",
    "android.permission.SYSTEM_ALERT_WINDOW",
    "android.permission.REQUEST_INSTALL_PACKAGES",
    "android.permission.READ_CONTACTS",
    "android.permission.READ_CALL_LOG",
    "android.permission.RECORD_AUDIO",
    "android.permission.CAMERA",
    "android.permission.INTERNET",
    "android.permission.RECEIVE_BOOT_COMPLETED",
]

HIGH_RISK_PERMISSIONS = {
    "android.permission.READ_SMS",
    "android.permission.RECEIVE_SMS",
    "android.permission.SEND_SMS",
    "android.permission.BIND_ACCESSIBILITY_SERVICE",
    "android.permission.SYSTEM_ALERT_WINDOW",
    "android.permission.REQUEST_INSTALL_PACKAGES",
}

PACKAGE_RE = re.compile(rb"([a-z][a-z0-9_]*\.[a-z][a-z0-9_]*\.[a-z][a-z0-9_.]{1,60})")


class APKAudioService:
    """Performs non-executing static APK inspection and user-submitted call/transcript scam detection."""

    def __init__(self, db: Session | None = None) -> None:
        self.db = db

    def analyze_apk(
        self,
        filename: str,
        raw_bytes: bytes,
        user: User | None = None,
        save_to_history: bool = False,
    ) -> APKAnalysisResponse:
        if not filename.lower().endswith(".apk"):
            raise ValidationAppError("Only .apk package files are supported.")
        if len(raw_bytes) > 25 * 1024 * 1024:
            raise ValidationAppError("APK file exceeds 25 MB upload limit.")

        sha256_hex = hashlib.sha256(raw_bytes).hexdigest()

        try:
            with zipfile.ZipFile(io.BytesIO(raw_bytes), "r") as zf:
                names = set(zf.namelist())
                if "AndroidManifest.xml" not in names:
                    raise ValidationAppError("Invalid APK archive: missing AndroidManifest.xml.")
                manifest_bytes = zf.read("AndroidManifest.xml")
                # Also scan UTF-16LE encoded strings inside binary AXML
                manifest_text = manifest_bytes.decode("latin-1", errors="ignore")
                manifest_utf16 = manifest_bytes.decode("utf-16-le", errors="ignore")
                combined_manifest = f"{manifest_text}\n{manifest_utf16}"
        except zipfile.BadZipFile as exc:
            raise ValidationAppError("Uploaded file is not a valid ZIP/APK archive.") from exc

        permissions_found = [
            perm for perm in KNOWN_ANDROID_PERMISSIONS if perm in combined_manifest
        ]
        pkg_match = PACKAGE_RE.search(manifest_bytes)
        package_name = pkg_match.group(1).decode("ascii", errors="ignore") if pkg_match else None

        indicators: list[dict] = []
        score = 20  # Sideloaded APKs outside Play Store always carry inherent baseline risk

        risky_found = [p for p in permissions_found if p in HIGH_RISK_PERMISSIONS]
        if {"android.permission.READ_SMS", "android.permission.RECEIVE_SMS"} & set(risky_found):
            indicators.append({
                "code": "APK_SMS_INTERCEPTION",
                "title": "Requests SMS reading/receiving permissions (OTP theft risk)",
                "severity": "high",
                "detail": "Banking/KYC trojan APKs request SMS permissions to silently steal bank OTPs.",
            })
            score += 42

        if "android.permission.BIND_ACCESSIBILITY_SERVICE" in risky_found or "android.permission.SYSTEM_ALERT_WINDOW" in risky_found:
            indicators.append({
                "code": "APK_OVERLAY_OR_ACCESSIBILITY",
                "title": "Requests Accessibility or Screen Overlay permission",
                "severity": "high",
                "detail": "Can read screen content, capture PINs, or automate clicks inside banking apps.",
            })
            score += 38

        if "android.permission.REQUEST_INSTALL_PACKAGES" in risky_found:
            indicators.append({
                "code": "APK_DROPPER_CAPABILITY",
                "title": "Requests permission to install additional APK packages",
                "severity": "high",
                "detail": "Dropper APKs often download hidden malware payloads after initial install.",
            })
            score += 30

        if "android.permission.READ_CONTACTS" in permissions_found and "android.permission.INTERNET" in permissions_found:
            indicators.append({
                "code": "APK_CONTACT_EXFILTRATION",
                "title": "Requests both Contacts access and Internet access",
                "severity": "medium",
                "detail": "Predatory loan and spyware apps upload victim contact lists for harassment.",
            })
            score += 22

        score = max(0, min(100, score))
        risk_category = (
            "HIGH RISK"
            if score >= 60
            else "SUSPICIOUS INDICATORS FOUND"
            if score >= 30 or indicators
            else "NO KNOWN RED FLAGS YET — STAY CAUTIOUS"
        )
        explanation = (
            " ".join(f"{i['title']}: {i['detail']}" for i in indicators[:3])
            if indicators
            else "Static manifest inspection found no high-risk SMS/Accessibility permission combinations. However, sideloading APKs from WhatsApp/SMS links remains risky."
        )
        recommended_actions = [
            "Do not install APK files sent over WhatsApp, SMS, or Telegram (especially disguised as bank KYC, RTO challan, wedding invite, or courier apps).",
            "Install banking and government apps exclusively from official app stores.",
        ]
        limitations = [
            "Static analysis inspects the APK archive safely without executing it; it cannot detect every obfuscated malware family or guarantee safety.",
        ]

        analysis_id = None
        saved = False
        now = datetime.now(timezone.utc)
        if save_to_history and user is not None and self.db is not None:
            row = APKAnalysis(
                user_id=user.id,
                filename=filename[:255],
                file_size_bytes=len(raw_bytes),
                file_sha256=sha256_hex,
                package_name=package_name,
                permissions_found=permissions_found,
                risk_category=risk_category,
                risk_score=score,
                indicators=indicators,
                explanation=explanation,
                limitations=limitations,
            )
            self.db.add(row)
            self.db.commit()
            self.db.refresh(row)
            analysis_id = row.id
            saved = True
            now = row.created_at

        return APKAnalysisResponse(
            analysis_id=analysis_id,
            saved_to_history=saved,
            filename=filename[:255],
            file_size_bytes=len(raw_bytes),
            file_sha256=sha256_hex,
            package_name=package_name,
            permissions_found=permissions_found,
            risk_category=risk_category,
            risk_score=score,
            indicators=indicators,
            explanation=explanation,
            recommended_actions=recommended_actions,
            limitations=limitations,
            analyzed_at=now,
        )

    def analyze_audio_or_call(
        self,
        transcript: str,
        filename: str | None = None,
        audio_bytes: bytes | None = None,
        user: User | None = None,
        save_to_history: bool = False,
    ) -> AudioTranscriptResponse:
        file_sha256 = None
        if audio_bytes is not None:
            if len(audio_bytes) > 15 * 1024 * 1024:
                raise ValidationAppError("Audio file exceeds 15 MB size limit.")
            file_sha256 = hashlib.sha256(audio_bytes).hexdigest()

        if not transcript or not transcript.strip():
            raise ValidationAppError(
                "Provide a call transcript or scenario description for analysis (automatic external speech-to-text is not configured)."
            )

        rule_res = analyze_with_rules(transcript, category="Other")
        indicators = [ind.model_dump() for ind in rule_res.indicators]
        score = rule_res.rule_score
        lower = transcript.lower()

        scenario_detected = "general_call_scam"
        if re.search(r"\b(digital arrest|cbi|police|ncb|customs|parcel seized|drugs|stay on video|skype|whatsapp video)\b", lower):
            scenario_detected = "digital_arrest_impersonation"
            indicators.append({
                "code": "DIGITAL_ARREST_COERCION",
                "title": "Digital arrest / fake law-enforcement video-call coercion",
                "severity": "high",
                "description": "Indian police, CBI, ED, and customs NEVER arrest citizens over video calls or demand money to close investigations.",
            })
            score = max(score, 90)
        elif re.search(r"\b(anydesk|teamviewer|quicksupport|share screen|remote access)\b", lower):
            scenario_detected = "remote_access_call"
            score = max(score, 85)
        elif re.search(r"\b(otp|pin|cvv|kyc|bank manager|rbi)\b", lower):
            scenario_detected = "bank_impersonation_call"

        score = max(0, min(100, score))
        risk_category = (
            "HIGH RISK"
            if score >= 60
            else "SUSPICIOUS INDICATORS FOUND"
            if score >= 25 or indicators
            else "NO KNOWN RED FLAGS YET — STAY CAUTIOUS"
        )
        explanation = (
            " ".join(f"{i['title']}: {i.get('description', '')}" for i in indicators[:3])
            if indicators
            else "No known coercion or impersonation patterns were found in the supplied transcript."
        )
        guidance = [
            "Hang up immediately if a caller pressures you to stay on video call, keep matters secret, or transfer money.",
            "Call back any family member or bank ONLY on a verified saved/official number.",
            "Report digital arrest or scam calls at 1930 / cybercrime.gov.in / sancharsaathi.gov.in.",
        ]
        limitations = [
            "ScamShield AI analyzes only user-submitted transcripts/recordings—it does not monitor live phone or WhatsApp calls.",
            "No automated audio check can conclusively prove whether a voice is human or AI-synthesized.",
        ]

        analysis_id = None
        saved = False
        now = datetime.now(timezone.utc)
        if save_to_history and user is not None and self.db is not None:
            row = AudioAnalysis(
                user_id=user.id,
                filename=filename[:255] if filename else None,
                file_sha256=file_sha256,
                transcript_used=transcript.strip(),
                scenario_detected=scenario_detected,
                risk_category=risk_category,
                risk_score=score,
                indicators=indicators,
                explanation=explanation,
                limitations=limitations,
            )
            self.db.add(row)
            self.db.commit()
            self.db.refresh(row)
            analysis_id = row.id
            saved = True
            now = row.created_at

        return AudioTranscriptResponse(
            analysis_id=analysis_id,
            saved_to_history=saved,
            filename=filename,
            file_sha256=file_sha256,
            transcript_used=transcript.strip(),
            scenario_detected=scenario_detected,
            risk_category=risk_category,
            risk_score=score,
            indicators=indicators,
            explanation=explanation,
            immediate_safety_guidance=guidance,
            limitations=limitations,
            analyzed_at=now,
        )
