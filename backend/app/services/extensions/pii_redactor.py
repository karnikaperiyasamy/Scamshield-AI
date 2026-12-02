"""DPDP-aligned sensitive PII & credential redactor applied before external AI calls."""

from dataclasses import dataclass
import re

CARD_RE = re.compile(r"\b(?:\d[ -]*?){13,19}\b")
AADHAAR_RE = re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")
PAN_RE = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
OTP_VAL_RE = re.compile(r"(?i)\b((?:otp|pin|upi\s*pin|atm\s*pin|cvv|passcode)\s*(?:is|:|-|=)?\s*)(\d{4,8})\b")


@dataclass
class RedactionResult:
    redacted_text: str
    redaction_count: int
    redacted_types: list[str]


def redact_sensitive_pii(text: str) -> RedactionResult:
    """Redact OTP values, card numbers, Aadhaar numbers, and PANs while keeping context for AI."""
    redacted_types: list[str] = []
    total_count = 0

    def _add(kind: str, count: int) -> None:
        nonlocal total_count
        if count > 0:
            total_count += count
            if kind not in redacted_types:
                redacted_types.append(kind)

    updated, n_otp = OTP_VAL_RE.subn(r"\1[REDACTED_OTP_PIN]", text)
    _add("otp_or_pin", n_otp)

    updated, n_card = CARD_RE.subn(
        lambda m: "[REDACTED_CARD]" if len(re.sub(r"\D", "", m.group(0))) >= 13 else m.group(0),
        updated,
    )
    # Count actual card substitutions accurately
    card_count = updated.count("[REDACTED_CARD]")
    _add("payment_card", card_count)

    updated, n_aadhaar = AADHAAR_RE.subn("[REDACTED_AADHAAR]", updated)
    _add("aadhaar", n_aadhaar)

    updated, n_pan = PAN_RE.subn("[REDACTED_PAN]", updated)
    _add("pan_id", n_pan)

    return RedactionResult(
        redacted_text=updated,
        redaction_count=total_count,
        redacted_types=redacted_types,
    )
