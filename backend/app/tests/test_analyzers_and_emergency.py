"""Tests for Modules 05–11 & 15–17 (QR, Screenshot, Job, Loan, APK, Audio, Emergency & PDF)."""

import io
import zipfile

from PIL import Image

from app.core.rate_limiter import rate_limiter


def _register(client, email: str) -> str:
    rate_limiter.reset()
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Analyzer Tester",
            "email": email,
            "password": "StrongPassword!123",
            "confirm_password": "StrongPassword!123",
            "accept_terms": True,
        },
    )
    assert res.status_code == 201
    return res.json()["access_token"]


def _make_png_bytes(width: int = 400, height: int = 800, software_tag: str | None = None) -> bytes:
    img = Image.new("RGB", (width, height), color=(240, 244, 248))
    buf = io.BytesIO()
    exif = img.getexif()
    if software_tag:
        exif[0x0131] = software_tag  # EXIF Software tag
    img.save(buf, format="PNG", exif=exif.tobytes())
    return buf.getvalue()


def _make_apk_bytes(manifest_str: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("AndroidManifest.xml", manifest_str.encode("utf-8"))
        zf.writestr("classes.dex", b"dex\n035\x00")
    return buf.getvalue()


def test_qr_payment_and_screenshot_analysis(client) -> None:
    # UPI QR payload claiming refund
    qr_res = client.post(
        "/api/v1/qr-intelligence/analyze-payload",
        json={
            "payload": "upi://pay?pa=scammer@okaxis&pn=RefundDesk&am=4500&cu=INR&tn=Claim%20Refund",
            "context_note": "Seller told me to scan QR to receive refund",
        },
    )
    assert qr_res.status_code == 200
    assert qr_res.json()["payload_type"] == "upi_payment"
    assert qr_res.json()["risk_category"] == "HIGH RISK"
    assert qr_res.json()["parsed_fields"]["pa"] == "scammer@okaxis"

    # Edited payment screenshot EXIF detection
    edited_png = _make_png_bytes(software_tag="Adobe Photoshop 2025")
    ss_res = client.post(
        "/api/v1/payment-screenshot/analyze",
        files={"file": ("receipt.png", edited_png, "image/png")},
        data={"claimed_amount": "5000", "utr_number": "BAD!", "visible_text": "Paid Rs 100"},
    )
    assert ss_res.status_code == 200
    assert ss_res.json()["risk_category"] == "HIGH RISK"
    assert ss_res.json()["file_sha256"]

    # Invalid file upload rejected cleanly
    bad_ss = client.post(
        "/api/v1/payment-screenshot/analyze",
        files={"file": ("evil.png", b"not-an-image", "image/png")},
    )
    assert bad_ss.status_code == 422


def test_job_loan_apk_and_audio_analyzers(client) -> None:
    job_res = client.post(
        "/api/v1/job-intelligence/analyze",
        json={
            "company_name": "Global Tech",
            "recruiter_email": "hr.global@gmail.com",
            "offer_text": "Guaranteed placement! Work from home liking YouTube videos and earn Rs 5000 per day. Pay registration fee Rs 999.",
        },
    )
    assert job_res.status_code == 200
    assert job_res.json()["risk_category"] == "HIGH RISK"

    loan_res = client.post(
        "/api/v1/loan-intelligence/analyze",
        json={
            "lender_name": "QuickCash",
            "offer_text": "Instant loan without CIBIL! Pay processing fee Rs 1200 via UPI before disbursal and install apk.",
        },
    )
    assert loan_res.status_code == 200
    assert loan_res.json()["risk_category"] == "HIGH RISK"

    # Static APK analysis (without executing APK)
    malicious_apk = _make_apk_bytes(
        "com.fake.rtochallan android.permission.READ_SMS android.permission.RECEIVE_SMS "
        "android.permission.BIND_ACCESSIBILITY_SERVICE android.permission.INTERNET"
    )
    apk_res = client.post(
        "/api/v1/apk-analyzer/analyze",
        files={"file": ("rto-challan.apk", malicious_apk, "application/vnd.android.package-archive")},
    )
    assert apk_res.status_code == 200
    assert apk_res.json()["risk_category"] == "HIGH RISK"
    assert "android.permission.READ_SMS" in apk_res.json()["permissions_found"]

    # Reject non-APK extension
    bad_apk = client.post(
        "/api/v1/apk-analyzer/analyze",
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert bad_apk.status_code == 422

    # Audio / Digital Arrest transcript analysis
    audio_res = client.post(
        "/api/v1/audio-intelligence/analyze",
        data={
            "transcript": "This is CBI inspector. Your Aadhaar parcel has drugs. Stay on WhatsApp video for digital arrest and transfer money."
        },
    )
    assert audio_res.status_code == 200
    assert audio_res.json()["scenario_detected"] == "digital_arrest_impersonation"
    assert audio_res.json()["risk_category"] == "HIGH RISK"


def test_emergency_response_case_tasks_pdf_and_isolation(client) -> None:
    guidance = client.get("/api/v1/emergency/guidance/money_transferred")
    assert guidance.status_code == 200
    assert any(r["contact"] == "1930" for r in guidance.json()["official_india_resources"])

    token_a = _register(client, "em.a@example.com")
    token_b = _register(client, "em.b@example.com")

    create_res = client.post(
        "/api/v1/emergency/cases",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "title": "UPI Refund Transfer Fraud",
            "scenario": "money_transferred",
            "summary": "Transferred Rs 5000 after scanning fake refund QR.",
            "amount_lost": "Rs 5000",
        },
    )
    assert create_res.status_code == 201
    case_data = create_res.json()
    case_id = case_data["id"]
    first_task_id = case_data["tasks"][0]["id"]
    assert len(case_data["tasks"]) >= 4

    # Toggle task completion
    toggle_res = client.post(
        f"/api/v1/emergency/cases/{case_id}/tasks/{first_task_id}/toggle",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert toggle_res.status_code == 200
    assert toggle_res.json()["tasks"][0]["is_completed"] is True

    # Download real PDF report
    pdf_res = client.get(
        f"/api/v1/emergency/cases/{case_id}/report.pdf",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF-")

    # User B cannot access or download User A's emergency case
    assert (
        client.get(
            f"/api/v1/emergency/cases/{case_id}/report.pdf",
            headers={"Authorization": f"Bearer {token_b}"},
        ).status_code
        == 404
    )

    assert (
        client.delete(
            f"/api/v1/emergency/cases/{case_id}",
            headers={"Authorization": f"Bearer {token_a}"},
        ).status_code
        == 200
    )
