"""Comprehensive tests for Safe Feature Expansion capabilities, feature-flag degradation, security, and DPDP controls."""

from app.core.config import get_settings
from app.core.rate_limiter import rate_limiter
from app.models.user import User, UserRole
from app.services.extensions.pii_redactor import redact_sensitive_pii


def _register(client, email: str) -> str:
    rate_limiter.reset()
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Extension Tester",
            "email": email,
            "password": "StrongPassword!123",
            "confirm_password": "StrongPassword!123",
            "accept_terms": True,
        },
    )
    assert res.status_code == 201
    return res.json()["access_token"]


def test_pii_redactor_protects_secrets_before_external_ai() -> None:
    sample = "Share OTP 482910 and Aadhaar 1234 5678 9012 or PAN ABCDE1234F or card 4111 2222 3333 4444."
    redacted = redact_sensitive_pii(sample)
    assert "482910" not in redacted.redacted_text
    assert "1234 5678 9012" not in redacted.redacted_text
    assert "ABCDE1234F" not in redacted.redacted_text
    assert "4111 2222 3333 4444" not in redacted.redacted_text
    assert redacted.redaction_count >= 4
    assert "[REDACTED_OTP_PIN]" in redacted.redacted_text


def test_golden_hour_vault_integrity_and_owner_isolation(client) -> None:
    token_a = _register(client, "vault.a@example.com")
    token_b = _register(client, "vault.b@example.com")

    # 1. Golden Hour response + cybercrime.gov.in complaint draft
    gh = client.post(
        "/api/v1/extensions/golden-hour",
        json={
            "incident_time_iso": "2026-12-02T13:30:00+00:00",
            "bank_key": "sbi",
            "amount_lost": "Rs 5,000",
            "payment_channel": "UPI",
            "transaction_ref": "UTR432109876543",
            "scam_summary": "Caller tricked me into scanning QR for refund.",
            "accused_contact": "fraud@okaxis",
        },
    )
    assert gh.status_code == 200
    body = gh.json()
    assert "UTR432109876543" in body["complaint_draft"]
    assert "State Bank of India" in body["bank_guidance"]["name"]
    assert "does NOT submit FIRs" in body["complaint_draft"]

    # 2. Evidence Vault create + SHA-256 verify + cross-user isolation (User B blocked)
    v_create = client.post(
        "/api/v1/extensions/vault",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "title": "UPI Fraud Chat Screenshot Note",
            "evidence_type": "message",
            "content_excerpt": "Pay Rs 5000 to fraud@okaxis to receive refund",
        },
    )
    assert v_create.status_code == 201
    item = v_create.json()
    assert len(item["sha256_hash"]) == 64

    verify_a = client.post(
        f"/api/v1/extensions/vault/{item['id']}/verify",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert verify_a.status_code == 200
    assert verify_a.json()["integrity_status"] == "INTACT_MATCH"

    verify_b = client.post(
        f"/api/v1/extensions/vault/{item['id']}/verify",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert verify_b.status_code == 404


def test_guardian_confirmations_caller_check_and_campaigns(client) -> None:
    token_user = _register(client, "guard.user@example.com")

    # Add & accept trusted contact first
    inv = client.post(
        "/api/v1/family/contacts",
        headers={"Authorization": f"Bearer {token_user}"},
        json={"contact_name": "Sister", "contact_email": "sister@example.com", "relationship_label": "Sibling"},
    )
    contact_id = inv.json()["id"]

    # Negative: PENDING contact cannot receive guardian confirmation requests
    neg_conf = client.post(
        "/api/v1/extensions/guardian/confirmations",
        headers={"Authorization": f"Bearer {token_user}"},
        json={"contact_id": contact_id, "scenario_title": "Urgent Transfer", "risk_level": "HIGH RISK"},
    )
    assert neg_conf.status_code == 422 or neg_conf.status_code == 400

    # Accept consent -> confirmation works and updates status
    client.post(
        f"/api/v1/family/contacts/{contact_id}/consent?decision=ACCEPTED",
        headers={"Authorization": f"Bearer {token_user}"},
    )
    conf = client.post(
        "/api/v1/extensions/guardian/confirmations",
        headers={"Authorization": f"Bearer {token_user}"},
        json={
            "contact_id": contact_id,
            "scenario_title": "CBI Digital Arrest Demand",
            "risk_level": "HIGH RISK",
            "amount_at_risk": "Rs 25,000",
        },
    )
    assert conf.status_code == 201
    req_id = conf.json()["id"]

    resp = client.post(
        f"/api/v1/extensions/guardian/confirmations/{req_id}/respond",
        headers={"Authorization": f"Bearer {token_user}"},
        json={"decision": "BLOCKED_SCAM", "note": "Do not pay; police do not video-arrest."},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "BLOCKED_SCAM"

    # Caller check detects international spoofing + safety flows load
    caller = client.post("/api/v1/extensions/caller-check", json={"phone_number": "+447700900123"})
    assert caller.status_code == 200
    assert caller.json()["risk_score"] >= 50

    flows = client.get("/api/v1/extensions/safety-flows")
    assert flows.status_code == 200
    assert len(flows.json()["pause_before_paying_checklist"]) >= 4

    # Campaign clustering scopes safely to user
    campaigns = client.get(
        "/api/v1/extensions/campaigns",
        headers={"Authorization": f"Bearer {token_user}"},
    )
    assert campaigns.status_code == 200
    assert "validated_campaigns" in campaigns.json()


def test_threat_intel_duplicate_decay_dpdp_evaluation_and_feature_flags(client, db_session, monkeypatch) -> None:
    token_user = _register(client, "normal.dpdp@example.com")
    token_admin = _register(client, "admin.eval@example.com")
    admin_row = db_session.query(User).filter_by(email="admin.eval@example.com").one()
    admin_row.role = UserRole.ADMIN
    db_session.commit()

    # Non-admin ingesting with verified=True is clamped safely to verified=False
    ing1 = client.post(
        "/api/v1/extensions/threat-intel/ingest",
        headers={"Authorization": f"Bearer {token_user}"},
        json={"indicator_value": "fake-courier.xyz", "indicator_type": "domain", "base_score": 90, "verified": True},
    )
    assert ing1.status_code == 201
    assert ing1.json()["verified"] is False
    assert ing1.json()["duplicate_detected"] is False

    # Duplicate report increments count safely
    ing2 = client.post(
        "/api/v1/extensions/threat-intel/ingest",
        headers={"Authorization": f"Bearer {token_admin}"},
        json={"indicator_value": "fake-courier.xyz", "indicator_type": "domain", "base_score": 85, "verified": True},
    )
    assert ing2.status_code == 201
    assert ing2.json()["duplicate_detected"] is True
    assert ing2.json()["verified"] is True
    assert ing2.json()["report_count"] == 2

    lookup = client.get("/api/v1/extensions/threat-intel/lookup?value=fake-courier.xyz")
    assert lookup.status_code == 200
    assert lookup.json()["verified"] is True
    assert lookup.json()["decayed_reputation_score"] > 0

    # DPDP Privacy Preferences + Purge
    priv = client.put(
        "/api/v1/extensions/privacy",
        headers={"Authorization": f"Bearer {token_user}"},
        json={
            "redact_pii_before_ai": True,
            "auto_delete_scans_days": 30,
            "consent_offline_cache": True,
            "consent_guardian_alerts": False,
        },
    )
    assert priv.status_code == 200
    assert priv.json()["auto_delete_scans_days"] == 30

    # Trigger an authenticated scan so evaluation metrics reflect real DB records (while guest scans remain DB-free)
    client.post(
        "/api/v1/message-intelligence/analyze",
        headers={"Authorization": f"Bearer {token_user}"},
        json={"message": "URGENT OTP 991122 needed for KYC", "category": "SMS", "language": "en", "save_to_history": True},
    )

    # RBAC: normal user blocked from admin evaluation dashboard; ADMIN succeeds
    eval_user = client.get("/api/v1/extensions/admin/evaluation", headers={"Authorization": f"Bearer {token_user}"})
    assert eval_user.status_code == 403

    eval_admin = client.get("/api/v1/extensions/admin/evaluation", headers={"Authorization": f"Bearer {token_admin}"})
    assert eval_admin.status_code == 200
    assert eval_admin.json()["total_evaluations"] >= 1

    # Feature flag isolation: disabled channels return explicit 503 while core stays alive
    settings = get_settings()
    monkeypatch.setattr(settings, "FEATURE_WHATSAPP_INTEGRATION", False)
    wa_off = client.post(
        "/api/v1/extensions/reach/whatsapp/webhook",
        json={"sender_id": "919999999999", "text": "test"},
    )
    assert wa_off.status_code == 503

    monkeypatch.setattr(settings, "FEATURE_WHATSAPP_INTEGRATION", True)
    wa_on = client.post(
        "/api/v1/extensions/reach/whatsapp/webhook",
        json={"sender_id": "919999999999", "text": "Share OTP 123456 at http://sbi-kyc.xyz"},
    )
    assert wa_on.status_code == 200
    assert wa_on.json()["assessment"]["risk_category"] == "HIGH RISK"

    # Browser extension endpoint works safely
    ext = client.post(
        "/api/v1/extensions/reach/browser-check",
        json={"url": "http://sbi-kyc-update.xyz/login", "page_title": "SBI Update"},
    )
    assert ext.status_code == 200
    assert ext.json()["risk_category"] == "HIGH RISK"


def test_voice_transcription_validation_and_whisper_fallback(client, monkeypatch) -> None:
    import httpx
    from app.services.extensions import evaluation_and_reach_service as mod

    settings = get_settings()
    monkeypatch.setattr(settings, "FEATURE_VOICE_INTERFACE", True)

    # Empty audio file is rejected cleanly
    empty_res = client.post(
        "/api/v1/extensions/voice/transcribe",
        files={"file": ("empty.webm", b"", "audio/webm")},
        data={"language": "en"},
    )
    assert empty_res.status_code == 400

    # Disabled AI provider returns honest 503
    monkeypatch.setattr(settings, "AI_PROVIDER", "disabled")
    disabled_res = client.post(
        "/api/v1/extensions/voice/transcribe",
        files={"file": ("clip.webm", b"RIFFDATA", "audio/webm")},
        data={"language": "ta"},
    )
    assert disabled_res.status_code == 503

    # Configured Groq Whisper returns real transcript
    monkeypatch.setattr(settings, "AI_PROVIDER", "groq")
    monkeypatch.setattr(settings, "AI_API_KEY", "gsk_test_dummy_key_for_unit_test")

    class _FakeResp:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {"text": "Share OTP immediately for bank KYC"}

    class _FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def post(self, *args, **kwargs):
            return _FakeResp()

    monkeypatch.setattr(mod.httpx, "Client", _FakeClient)
    ok_res = client.post(
        "/api/v1/extensions/voice/transcribe",
        files={"file": ("clip.webm", b"RIFFDATA", "audio/webm")},
        data={"language": "en"},
    )
    assert ok_res.status_code == 200
    assert ok_res.json()["transcript"] == "Share OTP immediately for bank KYC"
    assert ok_res.json()["provider"] == "groq-whisper"
