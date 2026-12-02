"""Tests for Family Guardian, Education, Cyber Health, Community Intel, Notifications & Admin Panel."""

from app.core.rate_limiter import rate_limiter
from app.models.user import User, UserRole


def _register(client, email: str) -> tuple[str, str]:
    rate_limiter.reset()
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Ecosystem Tester",
            "email": email,
            "password": "StrongPassword!123",
            "confirm_password": "StrongPassword!123",
            "accept_terms": True,
        },
    )
    assert res.status_code == 201
    return res.json()["access_token"], res.json()["user"]["id"]


def test_family_education_health_community_and_admin_moderation(client, db_session) -> None:
    token_user, _ = _register(client, "member@example.com")
    token_admin, _ = _register(client, "admin@example.com")

    # Promote admin@example.com to ADMIN
    admin_row = db_session.query(User).filter_by(email="admin@example.com").one()
    admin_row.role = UserRole.ADMIN
    db_session.commit()

    # 1. Family Guardian invite -> consent -> notification -> delete
    inv = client.post(
        "/api/v1/family/contacts",
        headers={"Authorization": f"Bearer {token_user}"},
        json={
            "contact_name": "Parent Guardian",
            "contact_email": "parent@example.com",
            "relationship_label": "Parent",
            "share_high_risk_alerts": True,
            "share_incident_summary": False,
        },
    )
    assert inv.status_code == 201
    contact_id = inv.json()["id"]
    assert inv.json()["status"] == "PENDING"
    assert inv.json()["email_delivery"]["mode"] in {"dev_outbox", "test_domain_outbox"}

    acc = client.post(
        f"/api/v1/family/contacts/{contact_id}/consent?decision=ACCEPTED",
        headers={"Authorization": f"Bearer {token_user}"},
    )
    assert acc.status_code == 200
    assert acc.json()["status"] == "ACCEPTED"

    notifs = client.get(
        "/api/v1/notifications",
        headers={"Authorization": f"Bearer {token_user}"},
    )
    assert notifs.status_code == 200
    assert len(notifs.json()) >= 1

    # 2. Education quizzes (6 modules, localized in Tamil & Hindi) & Cyber Health checklist
    mods = client.get("/api/v1/learn/modules?lang=ta")
    assert mods.status_code == 200
    assert len(mods.json()["modules"]) >= 6

    quiz = client.post(
        "/api/v1/learn/quiz",
        headers={"Authorization": f"Bearer {token_user}"},
        json={"module_slug": "upi-qr-safety", "answers": [1, 2, 1]},
    )
    assert quiz.status_code == 200
    assert quiz.json()["score"] == 100

    health1 = client.get(
        "/api/v1/health-center",
        headers={"Authorization": f"Bearer {token_user}"},
    )
    assert health1.status_code == 200
    score1 = health1.json()["score"]

    health2 = client.post(
        "/api/v1/health-center/checklist/mfa_enabled/toggle",
        headers={"Authorization": f"Bearer {token_user}"},
    )
    assert health2.status_code == 200
    assert health2.json()["score"] > score1

    # 3. Community Threat Intelligence: pending reports NEVER auto-appear in validated trends
    rep = client.post(
        "/api/v1/community/reports",
        headers={"Authorization": f"Bearer {token_user}"},
        json={
            "scam_category": "Digital Arrest",
            "region": "Tamil Nadu",
            "pattern_summary": "Fake courier parcel callers claiming Mumbai customs seizure.",
            "indicator_value": "fake-customs-domain.xyz",
        },
    )
    assert rep.status_code == 201
    report_id = rep.json()["id"]
    assert rep.json()["status"] == "PENDING_REVIEW"

    trends_before = client.get("/api/v1/community/trends?region=Tamil%20Nadu")
    assert trends_before.status_code == 200
    assert len(trends_before.json()) == 0

    # Normal USER cannot access Admin panel (403)
    assert (
        client.get(
            "/api/v1/admin/overview",
            headers={"Authorization": f"Bearer {token_user}"},
        ).status_code
        == 403
    )

    # ADMIN moderates report -> VALIDATED -> audit logged -> visible in trends
    mod_res = client.post(
        f"/api/v1/admin/reports/{report_id}/moderate",
        headers={"Authorization": f"Bearer {token_admin}"},
        json={"status": "VALIDATED", "review_note": "Verified pattern", "confidence": 0.9},
    )
    assert mod_res.status_code == 200
    assert mod_res.json()["status"] == "VALIDATED"

    trends_after = client.get("/api/v1/community/trends?region=Tamil%20Nadu")
    assert len(trends_after.json()) == 1

    audits = client.get(
        "/api/v1/admin/audit-logs",
        headers={"Authorization": f"Bearer {token_admin}"},
    )
    assert audits.status_code == 200
    assert len(audits.json()) >= 1
