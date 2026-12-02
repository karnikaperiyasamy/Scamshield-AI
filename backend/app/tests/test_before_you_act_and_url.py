"""Tests for Module 03 (Before-You-Act AI) and Module 04 (SSRF-safe URL Threat Intelligence)."""

from app.core.rate_limiter import rate_limiter
from app.models.before_you_act import BeforeYouActAssessment
from app.models.url_scan import URLScan


def _register_user(client, email: str) -> str:
    rate_limiter.reset()
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Safety Tester",
            "email": email,
            "password": "StrongPassword!123",
            "confirm_password": "StrongPassword!123",
            "accept_terms": True,
        },
    )
    assert res.status_code == 201
    return res.json()["access_token"]


def test_before_you_act_guest_and_authenticated_flows(client, db_session) -> None:
    rate_limiter.reset()

    # Guest digital arrest scenario
    res_da = client.post(
        "/api/v1/before-you-act/guest/evaluate",
        json={
            "scenario_type": "other",
            "situation": "Caller claiming to be CBI officer says parcel has drugs and put me under digital arrest on video call.",
            "channel": "WhatsApp Video",
            "amount_involved": "Rs 50,000",
        },
    )
    assert res_da.status_code == 200
    data_da = res_da.json()
    assert data_da["scenario_type"] == "digital_arrest"
    assert data_da["risk_category"] == "HIGH RISK"
    assert data_da["saved_to_history"] is False
    assert any(r["contact"] == "1930" for r in data_da["official_resources"])
    assert db_session.query(BeforeYouActAssessment).count() == 0

    # Guest QR code receive money scenario
    res_qr = client.post(
        "/api/v1/before-you-act/guest/evaluate",
        json={
            "scenario_type": "qr_code",
            "situation": "Buyer sent me a QR code and told me to scan and enter UPI PIN to receive Rs 2000 refund.",
        },
    )
    assert res_qr.status_code == 200
    assert res_qr.json()["risk_category"] == "HIGH RISK"

    # Authenticated user saves and isolates history
    token_a = _register_user(client, "bya.a@example.com")
    token_b = _register_user(client, "bya.b@example.com")

    auth_res = client.post(
        "/api/v1/before-you-act/evaluate",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "scenario_type": "screen_share_or_app",
            "situation": "Support agent asked me to install AnyDesk to verify my bank refund.",
            "save_to_history": True,
        },
    )
    assert auth_res.status_code == 200
    assessment_id = auth_res.json()["assessment_id"]
    assert auth_res.json()["saved_to_history"] is True

    hist_a = client.get(
        "/api/v1/before-you-act/history",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert hist_a.status_code == 200
    assert len(hist_a.json()) == 1

    # User B cannot see or delete User A's assessment
    hist_b = client.get(
        "/api/v1/before-you-act/history",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert hist_b.status_code == 200
    assert len(hist_b.json()) == 0
    assert (
        client.delete(
            f"/api/v1/before-you-act/history/{assessment_id}",
            headers={"Authorization": f"Bearer {token_b}"},
        ).status_code
        == 404
    )

    assert (
        client.delete(
            f"/api/v1/before-you-act/history/{assessment_id}",
            headers={"Authorization": f"Bearer {token_a}"},
        ).status_code
        == 200
    )


def test_url_analysis_ssrf_protection_phishing_and_isolation(client, db_session) -> None:
    rate_limiter.reset()

    # SSRF restricted targets must be blocked safely without outbound requests
    for dangerous in [
        "http://127.0.0.1:8000/admin",
        "http://localhost:5432",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.1/internal",
        "file:///etc/passwd",
        "javascript:alert(1)",
    ]:
        res = client.post(
            "/api/v1/url-intelligence/guest/analyze",
            json={"url": dangerous},
        )
        assert res.status_code == 200, f"Failed for {dangerous}"
        payload = res.json()
        assert payload["ssrf_blocked"] is True
        assert payload["risk_category"] == "HIGH RISK"

    assert db_session.query(URLScan).count() == 0

    # Phishing lookalike + APK + punycode
    phish_res = client.post(
        "/api/v1/url-intelligence/guest/analyze",
        json={"url": "http://sbi-kyc-update.xyz/login/app.apk"},
    )
    assert phish_res.status_code == 200
    assert phish_res.json()["ssrf_blocked"] is False
    assert phish_res.json()["risk_category"] == "HIGH RISK"
    codes = {i["code"] for i in phish_res.json()["detected_indicators"]}
    assert {"BRAND_IMPERSONATION", "HIGH_RISK_TLD", "EXECUTABLE_DOWNLOAD"}.issubset(codes)

    # Punycode homograph
    idn_res = client.post(
        "/api/v1/url-intelligence/guest/analyze",
        json={"url": "https://xn--pypal-4ve.com/signin"},
    )
    assert idn_res.status_code == 200
    assert idn_res.json()["has_homograph_risk"] is True

    # Official bank domain has no known structural red flags
    legit_res = client.post(
        "/api/v1/url-intelligence/guest/analyze",
        json={"url": "https://www.hdfcbank.com/personal/ways-to-bank"},
    )
    assert legit_res.status_code == 200
    assert legit_res.json()["risk_category"] == "NO KNOWN RED FLAGS YET — STAY CAUTIOUS"

    # Authenticated save + isolation
    token_a = _register_user(client, "url.a@example.com")
    token_b = _register_user(client, "url.b@example.com")

    save_res = client.post(
        "/api/v1/url-intelligence/analyze",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"url": "https://bit.ly/fake-refund", "save_to_history": True},
    )
    assert save_res.status_code == 200
    scan_id = save_res.json()["scan_id"]
    assert save_res.json()["is_shortener"] is True

    assert (
        client.delete(
            f"/api/v1/url-intelligence/history/{scan_id}",
            headers={"Authorization": f"Bearer {token_b}"},
        ).status_code
        == 404
    )
    assert (
        client.delete(
            f"/api/v1/url-intelligence/history/{scan_id}",
            headers={"Authorization": f"Bearer {token_a}"},
        ).status_code
        == 200
    )
