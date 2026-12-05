"""Golden Hour timer, official bank helplines, and cybercrime.gov.in complaint draft generator."""

from datetime import datetime, timezone

from app.core.config import get_settings
from app.utils.exceptions import AppError

VERIFIED_BANK_RESOURCES: dict[str, dict[str, str]] = {
    "sbi": {
        "name": "State Bank of India (SBI)",
        "helpline": "1800 1234 / 1800 2100 / 1800 11 1109 (Unauthorized Electronic Txn)",
        "portal": "https://sbi.co.in/",
        "action": "Block ATM card/UPI via YONO or SMS BLOCK, raise unauthorized transaction dispute immediately, and log complaint number.",
    },
    "hdfc": {
        "name": "HDFC Bank",
        "helpline": "1800 1600 / 1800 2600",
        "portal": "https://www.hdfcbank.com/",
        "action": "Hotlist cards/netbanking via official HDFC MobileBanking app and report fraud immediately.",
    },
    "icici": {
        "name": "ICICI Bank",
        "helpline": "1800 1080",
        "portal": "https://www.icicibank.com/",
        "action": "Block card/UPI in iMobile Pay and report unauthorized debit via 1800 1080.",
    },
    "axis": {
        "name": "Axis Bank",
        "helpline": "1860 419 5555 / 1860 500 5555",
        "portal": "https://www.axisbank.com/",
        "action": "Freeze debit channel inside Axis Mobile app and obtain fraud dispute ticket ID.",
    },
    "upi_other": {
        "name": "Other Bank / UPI App (NPCI)",
        "helpline": "1930 (National Cyber Fraud Helpline) + bank helpline on card back",
        "portal": "https://www.npci.org.in/",
        "action": "Call 1930 first so funds may be flagged before settlement, then dispute inside your UPI/bank app.",
    },
}


class GoldenHourService:
    """Computes Golden Hour response urgency and auto-fills user-reviewed cybercrime.gov.in drafts."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def build_response_plan(
        self,
        incident_time_iso: str | None,
        bank_key: str,
        amount_lost: str,
        payment_channel: str,
        transaction_ref: str,
        scam_summary: str,
        accused_contact: str | None = None,
        victim_city: str | None = None,
    ) -> dict:
        if not self.settings.FEATURE_GOLDEN_HOUR_DRAFTS:
            raise AppError("Golden Hour and complaint draft module is currently disabled.", status_code=503)

        now = datetime.now(timezone.utc)
        elapsed_minutes = 0
        if incident_time_iso:
            try:
                parsed = datetime.fromisoformat(incident_time_iso.replace("Z", "+00:00"))
                if parsed.tzinfo is None:
                    parsed = parsed.replace(tzinfo=timezone.utc)
                elapsed_minutes = max(0, int((now - parsed.astimezone(timezone.utc)).total_seconds() // 60))
            except ValueError:
                elapsed_minutes = 0

        if elapsed_minutes <= 60:
            window_status = "CRITICAL_GOLDEN_HOUR"
            window_label = "Within First 60 Minutes (Critical Golden Hour)"
            urgency_guidance = (
                "Act right now: dial 1930 immediately with your UTR/transaction reference and bank account number, "
                "then submit on cybercrime.gov.in to maximize chances of holding unsettled funds."
            )
        elif elapsed_minutes <= 24 * 60:
            window_status = "URGENT_24H_WINDOW"
            window_label = "Within 24 Hours (Urgent Reporting Window)"
            urgency_guidance = (
                "Call 1930 and file on cybercrime.gov.in immediately, notify your bank's fraud desk in writing, "
                "and store bank receipts and call logs in the Evidence Vault."
            )
        else:
            window_status = "POST_24H_RECOVERY"
            window_label = "Beyond 24 Hours (Formal Complaint & Evidence Tracking)"
            urgency_guidance = (
                "File a formal complaint at cybercrime.gov.in and your nearest cyber police station with SHA-256 "
                "preserved chat screenshots, bank statements, and transaction references."
            )

        bank_info = VERIFIED_BANK_RESOURCES.get(bank_key.lower(), VERIFIED_BANK_RESOURCES["upi_other"])
        draft_text = (
            "=== DRAFT CYBERCRIME COMPLAINT SUMMARY (FOR CYBERCRIME.GOV.IN / BANK FRAUD DESK) ===\n"
            f"Generated On (UTC): {now.strftime('%Y-%m-%d %H:%M UTC')}\n"
            f"City / State (Optional): {victim_city or 'Not specified'}\n"
            f"Payment Channel: {payment_channel}\n"
            f"Bank / Provider: {bank_info['name']}\n"
            f"Transaction / UTR Reference: {transaction_ref or 'Not provided'}\n"
            f"Amount Reported: {amount_lost or 'Not specified'}\n"
            f"Suspected Fraudster Contact / UPI / URL: {accused_contact or 'Not provided'}\n"
            f"Approximate Incident Time: {incident_time_iso or 'Not provided'} (~{elapsed_minutes} mins elapsed)\n\n"
            "Incident Description:\n"
            f"{scam_summary.strip()}\n\n"
            "Action Requested:\n"
            "Requesting urgent transaction lien/hold inquiry as per RBI/cybercrime reporting protocols and "
            "acknowledgment reference number.\n"
            "=== IMPORTANT NOTICE: User-prepared draft only. SafeSphere AI does NOT submit FIRs/complaints or freeze accounts automatically. ==="
        )

        return {
            "elapsed_minutes": elapsed_minutes,
            "window_status": window_status,
            "window_label": window_label,
            "urgency_guidance": urgency_guidance,
            "bank_guidance": bank_info,
            "official_portals": [
                {"name": "National Cyber Crime Helpline", "contact": "1930", "url": "https://cybercrime.gov.in/"},
                {"name": "Sanchar Saathi (Chakshu)", "contact": "Online Portal", "url": "https://sancharsaathi.gov.in/"},
            ],
            "complaint_draft": draft_text,
            "disclaimer": (
                "This auto-filled draft helps you report faster via 1930 or cybercrime.gov.in. "
                "SafeSphere AI cannot automatically freeze accounts, file official police FIRs, or guarantee recovery."
            ),
        }
