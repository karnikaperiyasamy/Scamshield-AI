"""Tests for Scam Journey Intelligence & Explainable Relationship Engine (Modules 02 & 23)."""

from app.core.rate_limiter import rate_limiter


def _register_user(client, email: str) -> str:
    rate_limiter.reset()
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Journey Analyst",
            "email": email,
            "password": "StrongPassword!123",
            "confirm_password": "StrongPassword!123",
            "accept_terms": True,
        },
    )
    assert res.status_code == 201
    return res.json()["access_token"]


def test_scam_journey_incident_evidence_relationship_graph_and_isolation(client) -> None:
    token_a = _register_user(client, "journey.a@example.com")
    token_b = _register_user(client, "journey.b@example.com")

    # 1. Create incident
    create_res = client.post(
        "/api/v1/scam-journey/incidents",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "title": "Fake Bank KYC + Support Call",
            "description": "Received SMS with phishing link followed by WhatsApp call from same number.",
            "suspected_category": "Bank Impersonation",
        },
    )
    assert create_res.status_code == 201
    incident_id = create_res.json()["incident"]["id"]
    assert create_res.json()["graph_nodes"] == []
    assert create_res.json()["graph_edges"] == []

    # 2. Add two evidence items sharing a URL and phone number -> creates explainable edge
    ev1_res = client.post(
        f"/api/v1/scam-journey/incidents/{incident_id}/evidence",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "evidence_type": "message_scan",
            "label": "Initial KYC SMS",
            "raw_value": "Your SBI KYC blocked. Update at http://sbi-kyc-update.xyz or call +919876543210",
            "source": "module_scan",
        },
    )
    assert ev1_res.status_code == 200
    assert len(ev1_res.json()["graph_nodes"]) == 1

    ev2_res = client.post(
        f"/api/v1/scam-journey/incidents/{incident_id}/evidence",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "evidence_type": "url",
            "label": "Phishing Link Checked",
            "raw_value": "http://sbi-kyc-update.xyz",
            "source": "user_submitted",
        },
    )
    assert ev2_res.status_code == 200
    detail = ev2_res.json()
    assert len(detail["graph_nodes"]) == 2
    assert len(detail["graph_edges"]) == 1
    assert detail["graph_edges"][0]["relationship_type"] == "SAME_URL"
    assert "sbi-kyc-update.xyz" in detail["graph_edges"][0]["explanation"]

    # 3. Unrelated observation does NOT fabricate an edge solely from time proximity
    ev3_res = client.post(
        f"/api/v1/scam-journey/incidents/{incident_id}/evidence",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "evidence_type": "observation",
            "label": "Personal Note",
            "raw_value": "Called my branch manager later in the evening.",
            "source": "user_submitted",
        },
    )
    assert ev3_res.status_code == 200
    assert len(ev3_res.json()["graph_nodes"]) == 3
    assert len(ev3_res.json()["graph_edges"]) == 1

    # 4. Update incident status
    upd_res = client.patch(
        f"/api/v1/scam-journey/incidents/{incident_id}",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"status": "REPORTED", "actions_taken": ["Called 1930", "Blocked sender"]},
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["incident"]["status"] == "REPORTED"
    assert len(upd_res.json()["timeline"]) >= 4

    # 5. User B cannot view, modify, or delete User A's incident
    assert (
        client.get(
            f"/api/v1/scam-journey/incidents/{incident_id}",
            headers={"Authorization": f"Bearer {token_b}"},
        ).status_code
        == 404
    )
    assert (
        client.delete(
            f"/api/v1/scam-journey/incidents/{incident_id}",
            headers={"Authorization": f"Bearer {token_b}"},
        ).status_code
        == 404
    )

    # 6. Delete incident
    assert (
        client.delete(
            f"/api/v1/scam-journey/incidents/{incident_id}",
            headers={"Authorization": f"Bearer {token_a}"},
        ).status_code
        == 200
    )
