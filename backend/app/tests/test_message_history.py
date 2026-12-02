"""Tests for authenticated scan saving, history isolation, feedback, and deletion."""

from app.core.rate_limiter import rate_limiter
from app.models.message_feedback import MessageFeedback
from app.models.message_scan import MessageScan


def _register_and_get_token(client, email: str) -> str:
    rate_limiter.reset()
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": f"User {email.split('@')[0]}",
            "email": email,
            "password": "StrongPassword!123",
            "confirm_password": "StrongPassword!123",
            "accept_terms": True,
        },
    )
    assert res.status_code == 201
    return res.json()["access_token"]


def test_authenticated_scan_history_isolation_feedback_and_deletion(client, db_session) -> None:
    token_a = _register_and_get_token(client, "usera@example.com")
    token_b = _register_and_get_token(client, "userb@example.com")

    # User A analyzes and saves scan
    scan_res = client.post(
        "/api/v1/message-intelligence/analyze",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "message": "Your bank KYC expired. Share OTP 998877 at http://tinyurl.com/fakekyc",
            "category": "Bank Alert",
            "language": "en",
            "save_to_history": True,
        },
    )
    assert scan_res.status_code == 200
    scan_data = scan_res.json()
    assert scan_data["saved_to_history"] is True
    scan_id = scan_data["scan_id"]
    assert scan_id is not None

    # Guest-to-user explicit save flow
    explicit_save = client.post(
        "/api/v1/message-intelligence/save",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "message": "Guaranteed placement job offer, pay Rs 500 registration fee.",
            "category": "Job Offer",
            "language": "en",
        },
    )
    assert explicit_save.status_code == 201
    second_id = explicit_save.json()["scan_id"]

    # User A sees 2 items in history
    hist_a = client.get(
        "/api/v1/message-intelligence/history",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert hist_a.status_code == 200
    assert hist_a.json()["total"] == 2

    # User B sees 0 items and CANNOT view, feedback, or delete User A's scan
    hist_b = client.get(
        "/api/v1/message-intelligence/history",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert hist_b.status_code == 200
    assert hist_b.json()["total"] == 0

    assert (
        client.get(
            f"/api/v1/message-intelligence/history/{scan_id}",
            headers={"Authorization": f"Bearer {token_b}"},
        ).status_code
        == 404
    )
    assert (
        client.delete(
            f"/api/v1/message-intelligence/history/{scan_id}",
            headers={"Authorization": f"Bearer {token_b}"},
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/v1/message-intelligence/feedback",
            headers={"Authorization": f"Bearer {token_b}"},
            json={"scan_id": scan_id, "feedback_type": "accurate", "comment": "Cross-user attempt"},
        ).status_code
        == 404
    )

    # User A submits feedback on their own scan
    fb_res = client.post(
        "/api/v1/message-intelligence/feedback",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "scan_id": scan_id,
            "feedback_type": "accurate",
            "comment": "Correctly flagged OTP request and shortened link.",
        },
    )
    assert fb_res.status_code == 201
    assert db_session.query(MessageFeedback).count() == 1

    # User A deletes single scan, then clears remaining history
    del_one = client.delete(
        f"/api/v1/message-intelligence/history/{scan_id}",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert del_one.status_code == 200
    assert db_session.query(MessageScan).count() == 1

    clear_all = client.delete(
        "/api/v1/message-intelligence/history",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert clear_all.status_code == 200
    assert db_session.query(MessageScan).count() == 0
    assert second_id is not None
