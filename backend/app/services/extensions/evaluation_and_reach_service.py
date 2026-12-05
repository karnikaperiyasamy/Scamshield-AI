"""DPDP Privacy Preferences, Retention Purge, Internal AI Evaluation Dashboard & Feature-Flagged Reach Webhooks."""

from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.rate_limiter import rate_limiter
from app.models.extensions import DetectionEvaluation, UserPrivacyPreference
from app.models.message_scan import MessageScan
from app.models.user import User
from app.schemas.message import MessageAnalyzeRequest
from app.schemas.safety import URLAnalyzeRequest
from app.services.message_analysis_service import MessageAnalysisService
from app.services.url_analysis_service import URLAnalysisService
from app.utils.exceptions import AppError, RateLimitError


class PrivacyAndEvaluationService:
    """Manages DPDP consent/retention preferences and internal detection quality metrics."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()

    def get_privacy_preferences(self, user: User) -> dict:
        row = self.db.get(UserPrivacyPreference, user.id)
        if row is None:
            row = UserPrivacyPreference(
                user_id=user.id,
                redact_pii_before_ai=True,
                auto_delete_scans_days=self.settings.SCAN_RETENTION_DAYS,
                consent_offline_cache=True,
                consent_guardian_alerts=True,
            )
            self.db.add(row)
            self.db.commit()
            self.db.refresh(row)
        return {
            "redact_pii_before_ai": row.redact_pii_before_ai,
            "auto_delete_scans_days": row.auto_delete_scans_days,
            "consent_offline_cache": row.consent_offline_cache,
            "consent_guardian_alerts": row.consent_guardian_alerts,
            "dpdp_notice": (
                "Under India's DPDP principles, you control PII redaction before external AI calls, "
                "retention duration, and family alert consent."
            ),
            "updated_at": row.updated_at.isoformat(),
        }

    def update_privacy_preferences(
        self,
        user: User,
        redact_pii_before_ai: bool,
        auto_delete_scans_days: int,
        consent_offline_cache: bool,
        consent_guardian_alerts: bool,
    ) -> dict:
        row = self.db.get(UserPrivacyPreference, user.id)
        if row is None:
            row = UserPrivacyPreference(user_id=user.id)
        row.redact_pii_before_ai = redact_pii_before_ai
        row.auto_delete_scans_days = max(1, min(3650, auto_delete_scans_days))
        row.consent_offline_cache = consent_offline_cache
        row.consent_guardian_alerts = consent_guardian_alerts
        row.updated_at = datetime.now(timezone.utc)
        self.db.add(row)
        self.db.commit()
        return self.get_privacy_preferences(user)

    def purge_expired_scans(self, user: User) -> dict:
        prefs = self.get_privacy_preferences(user)
        days = int(prefs["auto_delete_scans_days"])
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        res = self.db.execute(
            delete(MessageScan).where(
                MessageScan.user_id == user.id,
                MessageScan.created_at < cutoff,
            )
        )
        self.db.commit()
        return {"deleted_scans": res.rowcount or 0, "retention_days": days}

    def get_evaluation_dashboard(self) -> dict:
        """Strictly empirical internal metrics from recorded DetectionEvaluation rows—never fabricated."""
        if not self.settings.FEATURE_EVALUATION_DASHBOARD:
            raise AppError("Evaluation dashboard is currently disabled.", status_code=503)

        total = int(self.db.execute(select(func.count()).select_from(DetectionEvaluation)).scalar() or 0)
        fp_count = int(
            self.db.execute(
                select(func.count()).select_from(DetectionEvaluation).where(DetectionEvaluation.is_false_positive.is_(True))
            ).scalar()
            or 0
        )
        fn_count = int(
            self.db.execute(
                select(func.count()).select_from(DetectionEvaluation).where(DetectionEvaluation.is_false_negative.is_(True))
            ).scalar()
            or 0
        )
        ai_failures = int(
            self.db.execute(
                select(func.count())
                .select_from(DetectionEvaluation)
                .where(
                    DetectionEvaluation.ai_provider_status.notin_(["ai_active", "ai_not_configured", "user_feedback"])
                )
            ).scalar()
            or 0
        )
        avg_conf = self.db.execute(select(func.avg(DetectionEvaluation.confidence))).scalar()
        total_redacted = int(
            self.db.execute(select(func.sum(DetectionEvaluation.pii_redacted_count))).scalar() or 0
        )

        rows = self.db.execute(
            select(
                DetectionEvaluation.message_category,
                func.count(DetectionEvaluation.id),
                func.avg(DetectionEvaluation.predicted_score),
            ).group_by(DetectionEvaluation.message_category)
        ).all()

        by_category = [
            {
                "category": cat,
                "count": int(cnt),
                "avg_risk_score": round(float(avg_score or 0.0), 1),
            }
            for cat, cnt, avg_score in rows
        ]

        return {
            "total_evaluations": total,
            "false_positives_reported": fp_count,
            "false_negatives_reported": fn_count,
            "ai_provider_failures": ai_failures,
            "total_pii_secrets_redacted": total_redacted,
            "average_confidence": round(float(avg_conf), 3) if avg_conf is not None else None,
            "by_category": by_category,
            "honesty_note": (
                "Metrics reflect only real recorded scans and user-reported feedback—no synthetic or estimated accuracy percentages are published."
            ),
        }


class ReachChannelService:
    """Feature-flagged adapters for WhatsApp, Telegram, Browser Extension, Android Share, and IVR."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()

    def handle_whatsapp_webhook(self, sender_id: str, text: str, client_ip: str) -> dict:
        if not self.settings.FEATURE_WHATSAPP_INTEGRATION:
            raise AppError(
                "WhatsApp bot integration is disabled (FEATURE_WHATSAPP_INTEGRATION=false).",
                status_code=503,
            )
        has_token = bool(self.settings.WHATSAPP_ACCESS_TOKEN.strip())
        analysis = MessageAnalysisService(self.db).analyze_for_guest(
            MessageAnalyzeRequest(message=text, category="WhatsApp", language="auto", save_to_history=False),
            client_ip=f"wa:{client_ip}",
        )
        return {
            "channel": "whatsapp",
            "outbound_reply_ready": has_token,
            "delivery_note": (
                "Processed via SafeSphere AI analyzer. Outbound Meta Cloud API reply requires WHATSAPP_ACCESS_TOKEN."
                if not has_token
                else "Processed and ready for outbound Meta Cloud API dispatch."
            ),
            "reply_preview": f"[{analysis.risk_category} ({analysis.risk_score}/100)] {analysis.explanation}",
            "assessment": analysis,
        }

    def handle_telegram_webhook(self, chat_id: str, text: str, client_ip: str) -> dict:
        if not self.settings.FEATURE_TELEGRAM_INTEGRATION:
            raise AppError(
                "Telegram bot integration is disabled (FEATURE_TELEGRAM_INTEGRATION=false).",
                status_code=503,
            )
        has_token = bool(self.settings.TELEGRAM_BOT_TOKEN.strip())
        analysis = MessageAnalysisService(self.db).analyze_for_guest(
            MessageAnalyzeRequest(message=text, category="Social Media", language="auto", save_to_history=False),
            client_ip=f"tg:{client_ip}",
        )
        return {
            "channel": "telegram",
            "chat_id": chat_id,
            "outbound_reply_ready": has_token,
            "delivery_note": (
                "Processed via SafeSphere AI analyzer. Outbound Telegram Bot API dispatch requires TELEGRAM_BOT_TOKEN."
                if not has_token
                else "Processed and ready for outbound Telegram Bot API reply."
            ),
            "reply_preview": f"[{analysis.risk_category} ({analysis.risk_score}/100)] {analysis.explanation}",
            "assessment": analysis,
        }

    def handle_browser_extension_check(self, url: str, page_title: str | None, client_ip: str) -> dict:
        if not self.settings.FEATURE_BROWSER_EXTENSION:
            raise AppError("Browser extension endpoint is disabled.", status_code=503)
        res = URLAnalysisService(self.db).analyze_guest(
            URLAnalyzeRequest(url=url, context_note=page_title, save_to_history=False),
            client_ip=f"ext:{client_ip}",
        )
        return {
            "channel": "browser_extension",
            "risk_category": res.risk_category,
            "risk_score": res.risk_score,
            "hostname": res.hostname,
            "explanation": res.explanation,
            "recommended_actions": res.recommended_actions,
            "limitations": res.limitations,
        }

    def handle_android_share(self, shared_text: str, source_app: str | None, client_ip: str) -> dict:
        if not self.settings.FEATURE_ANDROID_INTEGRATION:
            raise AppError("Android integration endpoint is disabled.", status_code=503)
        analysis = MessageAnalysisService(self.db).analyze_for_guest(
            MessageAnalyzeRequest(
                message=shared_text,
                category="SMS",
                language="auto",
                sender_information=source_app,
                save_to_history=False,
            ),
            client_ip=f"android:{client_ip}",
        )
        return {
            "channel": "android_share_intent",
            "source_app": source_app,
            "assessment": analysis,
            "policy_notice": "SafeSphere AI inspects only text/links explicitly shared by the user via Android Share.",
        }

    def handle_ivr_assist(self, language: str, caller_topic: str) -> dict:
        if not self.settings.FEATURE_IVR_ASSISTANCE:
            raise AppError(
                "IVR / missed-call assistance is disabled (FEATURE_IVR_ASSISTANCE=false).",
                status_code=503,
            )
        has_provider = bool(self.settings.IVR_PROVIDER_TOKEN.strip())
        scripts = {
            "ta": "உங்கள் OTP அல்லது UPI PIN-ஐ யாருடனும் பகிர வேண்டாம். பணம் இழந்திருந்தால் உடனே 1930-க்கு அழைக்கவும்.",
            "hi": "अपना OTP या UPI PIN किसी के साथ साझा न करें। यदि पैसे कट गए हैं तो तुरंत 1930 पर कॉल करें।",
            "en": "Never share OTPs, UPI PINs, or remote access. If money was transferred fraudulently, dial 1930 immediately.",
        }
        return {
            "channel": "ivr_assistance",
            "telephony_provider_connected": has_provider,
            "language": language,
            "voice_script": scripts.get(language, scripts["en"]),
            "topic": caller_topic,
            "limitation": "Live PSTN missed-call callback requires an authorized telephony provider (IVR_PROVIDER_TOKEN).",
        }

    def transcribe_voice_audio(
        self,
        *,
        audio_bytes: bytes,
        filename: str,
        content_type: str,
        language: str,
        client_ip: str,
    ) -> dict:
        if not self.settings.FEATURE_VOICE_INTERFACE:
            raise AppError("Voice interface is disabled.", status_code=503)

        allowed, retry_after = rate_limiter.check_and_consume(
            key=f"voice_stt:{client_ip}",
            limit=20,
            window_seconds=60,
        )
        if not allowed:
            raise RateLimitError(
                f"Voice transcription rate limit reached. Retry in {retry_after}s."
            )

        if not audio_bytes:
            raise AppError("Uploaded audio clip is empty.", status_code=400)
        if len(audio_bytes) > 10 * 1024 * 1024:
            raise AppError("Audio clip exceeds the 10 MB limit.", status_code=413)

        provider = (self.settings.AI_PROVIDER or "disabled").lower()
        api_key = self.settings.AI_API_KEY.strip()
        if provider not in ("groq", "openai") or not api_key:
            raise AppError(
                "Server voice transcription requires Groq or OpenAI AI_API_KEY configuration.",
                status_code=503,
            )

        base_url = (
            "https://api.groq.com/openai/v1"
            if provider == "groq"
            else "https://api.openai.com/v1"
        )
        model_name = "whisper-large-v3-turbo" if provider == "groq" else "whisper-1"
        safe_lang = language if language in ("en", "ta", "hi") else None

        data_fields = {"model": model_name}
        if safe_lang:
            data_fields["language"] = safe_lang

        try:
            with httpx.Client(timeout=max(20.0, self.settings.AI_TIMEOUT_SECONDS)) as client:
                resp = client.post(
                    f"{base_url}/audio/transcriptions",
                    headers={"Authorization": f"Bearer {api_key}"},
                    data=data_fields,
                    files={
                        "file": (
                            filename or "voice-note.webm",
                            audio_bytes,
                            content_type or "audio/webm",
                        )
                    },
                )
                resp.raise_for_status()
                result = resp.json()
        except Exception as exc:
            raise AppError(
                f"Voice transcription service temporarily unavailable ({type(exc).__name__}).",
                status_code=502,
            ) from exc

        transcript = str(result.get("text", "")).strip()
        return {
            "transcript": transcript,
            "language": safe_lang or "auto",
            "provider": f"{provider}-whisper",
        }
