"""Tests for Cross-Channel Correlation, Incident Escalation, and Integration Transparency."""

from app.core.rate_limiter import rate_limiter


def _register(client, email: str) -> str:
    rate_limiter.reset()
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Correlation User",
            "email": email,
            "password": "StrongPassword!123",
            "confirm_password": "StrongPassword!123",
            "accept_terms": True,
        },
    )
    assert res.status_code == 201
    return res.json()["access_token"]


def test_cross_channel_correlation_and_incident_escalation(client) -> None:
    token_a = _register(client, "corr.a@example.com")
    token_b = _register(client, "corr.b@example.com")

    # 1. Save a Message scan containing phishing domain + UPI + phone
    msg_res = client.post(
        "/api/v1/message-intelligence/analyze",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "message": "Pay verification fee to frauddesk@okaxis or visit http://sbi-kyc-update.xyz",
            "category": "SMS",
            "save_to_history": True,
        },
    )
    assert msg_res.status_code == 200
    msg_scan_id = msg_res.json()["scan_id"]

    # 2. Save a URL scan on the same domain
    url_res = client.post(
        "/api/v1/url-intelligence/analyze",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"url": "http://sbi-kyc-update.xyz/login", "save_to_history": True},
    )
    assert url_res.status_code == 200
    url_scan_id = url_res.json()["scan_id"]

    # 3. Correlate QR payload referencing the same UPI handle and domain -> matches both channels!
    corr_res = client.post(
        "/api/v1/intelligence/correlate",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "text": "upi://pay?pa=frauddesk@okaxis&pn=SBI%20KYC&tn=http://sbi-kyc-update.xyz",
            "exclude_record_id": url_scan_id,
        },
    )
    assert corr_res.status_code == 200
    data = corr_res.json()
    assert data["total_matches"] >= 1
    channels = {m["channel"] for m in data["matches"]}
    assert "Message Intelligence" in channels

    # 4. User B sees ZERO cross-channel matches from User A's data
    corr_b = client.post(
        "/api/v1/intelligence/correlate",
        headers={"Authorization": f"Bearer {token_b}"},
        json={"text": "frauddesk@okaxis http://sbi-kyc-update.xyz"},
    )
    assert corr_b.status_code == 200
    assert corr_b.json()["total_matches"] == 0

    # 5. Escalate scan directly into a new Scam Journey incident
    esc_res = client.post(
        "/api/v1/intelligence/attach-to-incident",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "new_incident_title": "SBI KYC Cross-Channel Fraud",
            "suspected_category": "Bank Impersonation",
            "evidence_type": "message_scan",
            "label": "SMS KYC Ask",
            "raw_value": "Pay verification fee to frauddesk@okaxis or visit http://sbi-kyc-update.xyz",
            "linked_scan_id": msg_scan_id,
        },
    )
    assert esc_res.status_code == 201
    assert len(esc_res.json()["evidence"]) == 1


def test_integration_transparency_endpoint_reports_honestly(client) -> None:
    res = client.get("/api/v1/system/integrations")
    assert res.status_code == 200
    items = res.json()
    names = {item["name"] for item in items}
    assert "PostgreSQL 17 Database" in names
    assert "External AI Semantic Analyzer" in names
    assert "Email Delivery Service" in names

    pg = next(i for i in items if i["name"] == "PostgreSQL 17 Database")
    assert "Connected" in pg["connection_status"]

    ai = next(i for i in items if i["name"] == "External AI Semantic Analyzer")
    assert "disabled" in ai["configuration_status"].lower() or "missing" in ai["configuration_status"].lower()
    # Ensure no API key or DB password ever leaks
    raw_text = str(items)
    assert "Karnika" not in raw_text


def test_assistant_endpoint_and_groq_mock(client, monkeypatch) -> None:
    rate_limiter.reset()
    # 1. Deterministic fallback when AI disabled
    res_fallback = client.post(
        "/api/v1/assistant/ask",
        json={
            "question": "Someone claims CBI digital arrest on WhatsApp video call and wants Rs 20000.",
            "language": "en",
        },
    )
    assert res_fallback.status_code == 200
    body = res_fallback.json()
    assert body["analysis_method"] == "rule-based"
    assert body["key_takeaways"]
    assert body["suggested_actions"]

    # 2. Mocked Groq provider returns ai-assisted response
    from app.core.config import get_settings
    from app.services import ai_service as ai_module

    settings = get_settings()
    settings.AI_PROVIDER = "groq"
    settings.AI_API_KEY = "gsk_test_dummy"

    def _fake_custom_call(self, provider: str, user_prompt: str, system_prompt: str = "") -> str:
        assert provider == "groq"
        return (
            '{"answer": "This is a classic digital arrest scam. Police never hold video-call arrests.", '
            '"key_takeaways": ["Law enforcement does not demand escrow money online"], '
            '"suggested_actions": ["Disconnect the call immediately and dial 1930."], '
            '"uncertainty_note": "Verify any official notice directly at a police station."}'
        )

    monkeypatch.setattr(ai_module.ExternalAIService, "_call_provider_custom", _fake_custom_call)
    res_ai = client.post(
        "/api/v1/assistant/ask",
        json={"question": "Should I stay on this CBI WhatsApp video call?", "language": "en"},
    )
    assert res_ai.status_code == 200
    assert res_ai.json()["analysis_method"] == "ai-assisted"
    assert "1930" in " ".join(res_ai.json()["suggested_actions"])


def test_smtp_email_notifications_and_synthetic_guard(client, monkeypatch) -> None:
    from app.core.config import get_settings
    from app.services.email_service import email_service

    settings = get_settings()
    settings.EMAIL_MODE = "smtp"
    settings.SMTP_HOST = "smtp.gmail.com"
    settings.SMTP_PORT = 587
    settings.SMTP_USERNAME = "sender@gmail.com"
    settings.SMTP_PASSWORD = "app-password-dummy"
    settings.SMTP_FROM_EMAIL = "sender@gmail.com"
    settings.SMTP_USE_TLS = True

    sent_messages: list[tuple[str, str]] = []

    class FakeSMTP:
        def __init__(self, host, port, timeout=10):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def ehlo(self):
            pass

        def starttls(self):
            pass

        def login(self, user, pw):
            pass

        def send_message(self, msg):
            sent_messages.append((msg["To"], msg["Subject"]))

    import smtplib
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)

    # Synthetic @example.com should go to local test_domain_outbox without calling SMTP
    synthetic = email_service.send_notification_email(
        recipient="synthetic.e2e@example.com",
        full_name="Synthetic",
        title="Test",
        message="Ignore synthetic",
    )
    assert synthetic.mode == "test_domain_outbox"
    assert len(sent_messages) == 0

    # Real recipient triggers SMTP delivery AND registration + high-risk scan + emergency email notifications
    token = _register(client, "realperson@gmail.com")
    assert any(to == "realperson@gmail.com" and "Verify" in subj for to, subj in sent_messages)

    client.post(
        "/api/v1/message-intelligence/analyze",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "message": "URGENT: Your bank KYC expired. Share OTP 998811 at http://sbi-kyc.xyz",
            "category": "Bank Alert",
            "save_to_history": True,
        },
    )
    assert any(to == "realperson@gmail.com" and "Threat Alert" in subj for to, subj in sent_messages)

    client.post(
        "/api/v1/emergency/cases",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "Urgent UPI Loss", "scenario": "money_transferred", "summary": "Sent Rs 1500"},
    )
    assert any(to == "realperson@gmail.com" and "Emergency Action Plan" in subj for to, subj in sent_messages)
