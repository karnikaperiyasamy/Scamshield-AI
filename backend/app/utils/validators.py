"""Input normalization and validation helpers."""

import re

CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def normalize_email(email: str) -> str:
    """Normalize email addresses consistently to lowercase without surrounding whitespace."""
    return email.strip().lower()


def sanitize_text_input(text: str) -> str:
    """
    Strip ASCII control characters while preserving tabs, newlines, and valid Unicode scripts.
    Raises ValueError if invalid UTF-16 surrogates are detected.
    """
    text.encode("utf-8", errors="strict")
    return CONTROL_CHAR_RE.sub("", text)


def validate_non_empty_message(message: str, max_length: int) -> str:
    """Validate message content is non-empty after stripping whitespace and within max length."""
    cleaned = sanitize_text_input(message)
    if not cleaned.strip():
        raise ValueError("Message content cannot be empty or whitespace only.")
    if len(cleaned) > max_length:
        raise ValueError(f"Message exceeds maximum allowed length of {max_length} characters.")
    return cleaned
