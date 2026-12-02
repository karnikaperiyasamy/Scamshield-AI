"""Tests for Guest analysis, multilingual scam detection, AI integration/fallback, and edge cases."""

import httpx
import pytest

from app.core.config import get_settings
from app.core.rate_limiter import rate_limiter
from app.models.message_scan import MessageScan
from app.services import ai_service as ai_module


def test_supported_languages_and_categories(client) -> None:
    langs_res = client.get("/api/v1/message-intelligence/supported-languages")
    cats_res = client.get("/api/v1/message-intelligence/supported-categories")
    assert langs_res.status_code == 200
    assert cats_res.status_code == 200

    lang_codes = {item["code"] for item in langs_res.json()["languages"]}
    assert {"auto", "en", "ta", "hi", "te", "ml", "kn", "bn", "mr", "gu"}.issubset(lang_codes)
    assert "WhatsApp" in cats_res.json()["categories"]
    assert "Bank Alert" in cats_res.json()["categories"]


def test_guest_analysis_scam_categories_and_no_cloud_storage(client, db_session) -> None:
    rate_limiter.reset()

    # 1. OTP + KYC threat (SMS)
    res_otp = client.post(
        "/api/v1/message-intelligence/guest/analyze",
        json={
            "message": "URGENT: Your SBI KYC is expired and account blocked in 2 hours. Share OTP 482910 at http://sbi-kyc-update.xyz immediately.",
            "category": "Bank Alert",
            "language": "auto",
            "sender_information": "+919876543210",
        },
    )
    assert res_otp.status_code == 200
    data_otp = res_otp.json()
    assert data_otp["saved_to_history"] is False
    assert data_otp["scan_id"] is None
    assert data_otp["risk_category"] == "HIGH RISK"
    assert data_otp["risk_score"] >= 70
    assert data_otp["analysis_method"] == "rule-based"
    assert data_otp["url_warnings"]
    assert data_otp["sender_warnings"]
    assert any("100% safe" in lim for lim in data_otp["limitations"])

    # Guest analysis must NEVER persist in PostgreSQL
    assert db_session.query(MessageScan).count() == 0

    # 2. UPI PIN / Refund scam (WhatsApp)
    res_upi = client.post(
        "/api/v1/message-intelligence/guest/analyze",
        json={
            "message": "Congrats! Your refund is pending. Enter your UPI PIN to receive Rs. 4500 or pay processing fee to helpdesk@okaxis",
            "category": "WhatsApp",
            "language": "en",
        },
    )
    assert res_upi.status_code == 200
    assert res_upi.json()["risk_category"] == "HIGH RISK"

    # 3. Job scam (Email)
    res_job = client.post(
        "/api/v1/message-intelligence/guest/analyze",
        json={
            "message": "Guaranteed placement! Work from home and earn Rs 5000 per day by liking YouTube videos. Pay registration fee Rs 999.",
            "category": "Job Offer",
            "language": "en",
            "sender_information": "hr.recruiter@gmail.com",
        },
    )
    assert res_job.status_code == 200
    assert res_job.json()["risk_category"] == "HIGH RISK"
    assert res_job.json()["sender_warnings"]

    # 4. Investment scam
    res_inv = client.post(
        "/api/v1/message-intelligence/guest/analyze",
        json={
            "message": "Join our VIP trading group! Risk-free investment, double your money in 7 days with guaranteed returns.",
            "category": "Investment Message",
            "language": "en",
        },
    )
    assert res_inv.status_code == 200
    assert res_inv.json()["risk_category"] == "HIGH RISK"

    # 5. Digital arrest / parcel seizure impersonation
    res_arrest = client.post(
        "/api/v1/message-intelligence/guest/analyze",
        json={
            "message": "This is CBI cyber crime officer. A FedEx parcel with drugs found in your name. You are under digital arrest, pay security deposit immediately.",
            "category": "Delivery Notification",
            "language": "en",
        },
    )
    assert res_arrest.status_code == 200
    assert res_arrest.json()["risk_category"] == "HIGH RISK"


def test_multilingual_tamil_hindi_and_code_switching(client) -> None:
    rate_limiter.reset()

    # Tamil script scam
    ta_res = client.post(
        "/api/v1/message-intelligence/guest/analyze",
        json={
            "message": "உங்கள் வங்கி கணக்கு முடக்கப்படும்! உடனடியாக உங்கள் ஓடிபி அனுப்புங்கள் https://bit.ly/3fake",
            "category": "SMS",
            "language": "auto",
        },
    )
    assert ta_res.status_code == 200
    assert "Tamil" in ta_res.json()["detected_language"]
    assert ta_res.json()["risk_category"] in {"HIGH RISK", "SUSPICIOUS INDICATORS FOUND"}

    # Hindi script scam
    hi_res = client.post(
        "/api/v1/message-intelligence/guest/analyze",
        json={
            "message": "आपका केवाईसी समाप्त हो गया है, खाता बंद होने से बचाने के लिए तुरंत अपना ओटीपी भेजें।",
            "category": "SMS",
            "language": "auto",
        },
    )
    assert hi_res.status_code == 200
    assert "Hindi" in hi_res.json()["detected_language"]
    assert hi_res.json()["risk_category"] in {"HIGH RISK", "SUSPICIOUS INDICATORS FOUND"}

    # Tanglish code-switching
    tanglish_res = client.post(
        "/api/v1/message-intelligence/guest/analyze",
        json={
            "message": "Unga account thadai seiyapadum, udane unga OTP anuppunga panam vangi kodunga.",
            "category": "WhatsApp",
            "language": "auto",
        },
    )
    assert tanglish_res.status_code == 200
    assert tanglish_res.json()["detected_language"] == "Mixed (Tamil + English)"
    assert tanglish_res.json()["risk_category"] in {"HIGH RISK", "SUSPICIOUS INDICATORS FOUND"}

    # Hinglish code-switching
    hinglish_res = client.post(
        "/api/v1/message-intelligence/guest/analyze",
        json={
            "message": "Aapka khata band ho jayega, jaldi OTP bhejo warna kanooni karwai hogi.",
            "category": "WhatsApp",
            "language": "auto",
        },
    )
    assert hinglish_res.status_code == 200
    assert hinglish_res.json()["detected_language"] == "Mixed (Hindi + English)"
    assert hinglish_res.json()["risk_category"] in {"HIGH RISK", "SUSPICIOUS INDICATORS FOUND"}


def test_legitimate_and_educational_messages_not_false_high_risk(client) -> None:
    rate_limiter.reset()

    # Legitimate bank OTP alert with do-not-share notice
    legit_otp = client.post(
        "/api/v1/message-intelligence/guest/analyze",
        json={
            "message": "Your OTP for online purchase at StoreXYZ is 482910. Do not share this OTP with anyone including bank staff.",
            "category": "SMS",
            "language": "en",
        },
    )
    assert legit_otp.status_code == 200
    assert legit_otp.json()["risk_category"] == "NO KNOWN RED FLAGS YET — STAY CAUTIOUS"
    assert "100% safe" not in legit_otp.json()["explanation"].lower()

    # Educational scam-awareness post quoting indicators
    edu_res = client.post(
        "/api/v1/message-intelligence/guest/analyze",
        json={
            "message": "Cyber crime awareness message: Beware of callers claiming your parcel was seized by customs or threatening digital arrest. Never pay security deposits and report fraud at 1930.",
            "category": "Social Media",
            "language": "en",
        },
    )
    assert edu_res.status_code == 200
    assert edu_res.json()["risk_category"] != "HIGH RISK"


def test_ai_provider_integration_and_failure_fallbacks(client, monkeypatch) -> None:
    rate_limiter.reset()
    settings = get_settings()

    # Case 1: Successful AI-assisted analysis (mocked HTTP transport)
    monkeypatch.setattr(settings, "AI_PROVIDER", "openai")
    monkeypatch.setattr(settings, "AI_API_KEY", "sk-test-valid-placeholder")

    def fake_success(self, provider: str, user_prompt: str) -> str:
        return (
            '{"risk_level": "suspicious", "semantic_risk_score": 55, "confidence": 0.84, '
            '"summary_explanation": "Uses subtle social engineering to push a quick transfer.", '
            '"is_educational_or_quoted": false, "social_engineering_tactics": ["authority_bias"], '
            '"suspicious_phrases": ["help me urgently"], "detected_indicators": [], '
            '"recommended_actions": ["Call the person directly on their known number"], '
            '"actions_to_avoid": ["Do not send money before verifying"]}'
        )

    monkeypatch.setattr(ai_module.ExternalAIService, "_call_provider", fake_success)
    ok_res = client.post(
        "/api/v1/message-intelligence/guest/analyze",
        json={
            "message": "Hey, I changed my phone number and need you to help me urgently with a transfer.",
            "category": "WhatsApp",
            "language": "en",
        },
    )
    assert ok_res.status_code == 200
    assert ok_res.json()["analysis_method"] == "ai-assisted"
    assert ok_res.json()["ai_provider_status"] == "ai_active"

    # Case 2: Timeout fallback
    def fake_timeout(self, provider: str, user_prompt: str) -> str:
        raise httpx.TimeoutException("timed out")

    monkeypatch.setattr(ai_module.ExternalAIService, "_call_provider", fake_timeout)
    timeout_res = client.post(
        "/api/v1/message-intelligence/guest/analyze",
        json={"message": "Share your OTP to unblock account.", "category": "SMS"},
    )
    assert timeout_res.status_code == 200
    assert timeout_res.json()["analysis_method"] == "rule-based"
    assert timeout_res.json()["ai_provider_status"] == "ai_timeout"
    assert timeout_res.json()["risk_category"] == "HIGH RISK"

    # Case 3: Malformed AI JSON fallback
    monkeypatch.setattr(
        ai_module.ExternalAIService, "_call_provider", lambda self, p, u: "NOT JSON AT ALL"
    )
    bad_json_res = client.post(
        "/api/v1/message-intelligence/guest/analyze",
        json={"message": "Please review this message carefully.", "category": "Email"},
    )
    assert bad_json_res.status_code == 200
    assert bad_json_res.json()["analysis_method"] == "rule-based"
    assert bad_json_res.json()["ai_provider_status"] == "ai_malformed_response"

    # Case 4: Empty AI response fallback
    monkeypatch.setattr(ai_module.ExternalAIService, "_call_provider", lambda self, p, u: "   ")
    empty_res = client.post(
        "/api/v1/message-intelligence/guest/analyze",
        json={"message": "Hello, checking in for tomorrow's meeting.", "category": "Email"},
    )
    assert empty_res.status_code == 200
    assert empty_res.json()["analysis_method"] == "rule-based"
    assert empty_res.json()["ai_provider_status"] == "ai_empty_response"

    # Restore settings
    monkeypatch.setattr(settings, "AI_PROVIDER", "disabled")
    monkeypatch.setattr(settings, "AI_API_KEY", "")
