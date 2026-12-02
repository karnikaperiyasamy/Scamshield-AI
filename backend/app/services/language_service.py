"""Multilingual script and code-switching detector for Indian and English messages."""

import re

from app.schemas.message import LANGUAGE_CODE_MAP

SCRIPT_RANGES = [
    ("Tamil", re.compile(r"[\u0B80-\u0BFF]")),
    ("Hindi/Devanagari", re.compile(r"[\u0900-\u097F]")),
    ("Telugu", re.compile(r"[\u0C00-\u0C7F]")),
    ("Malayalam", re.compile(r"[\u0D00-\u0D7F]")),
    ("Kannada", re.compile(r"[\u0C80-\u0CFF]")),
    ("Bengali", re.compile(r"[\u0980-\u09FF]")),
    ("Gujarati", re.compile(r"[\u0A80-\u0AFF]")),
]

TANGLISH_LEXICON = {
    "ungal", "unga", "anuppunga", "anupu", "kudunga", "kodunga", "vangi",
    "panam", "kandippa", "udane", "indru", "mudiyum", "ilavasam", "vaipu",
    "velaivaipu", "kattaayam", "kattanam", "thadai", "irukku", "illai",
    "seiyunga", "click pannunga", "pannunga", "unga account",
}

HINGLISH_LEXICON = {
    "aapka", "aapke", "khata", "khaata", "band", "bhejo", "bhejein", "jaldi",
    "paise", "paisa", "naukri", "inaam", "jeeta", "jeete", "giraftar",
    "surakshit", "turant", "abhi", "karo", "karen", "karein", "chahiye",
    "sampark", "sarkari", "thana", "kendra", "batao", "bataiye", "dijiye",
}


def detect_message_language(message: str, requested_language: str = "auto") -> str:
    """
    Detect Unicode script and Tamil/Hindi code-switching while honoring explicit language hints
    when appropriate.
    """
    counts: dict[str, int] = {}
    for label, pattern in SCRIPT_RANGES:
        found = len(pattern.findall(message))
        if found > 0:
            counts[label] = found

    latin_count = len(re.findall(r"[A-Za-z]", message))
    lowered = message.lower()
    tokens = set(re.findall(r"[a-z]+", lowered))

    tanglish_hits = sum(1 for word in TANGLISH_LEXICON if (" " in word and word in lowered) or word in tokens)
    hinglish_hits = sum(1 for word in HINGLISH_LEXICON if (" " in word and word in lowered) or word in tokens)

    # Disambiguate Devanagari between Hindi and Marathi when user selects Marathi
    if "Hindi/Devanagari" in counts:
        dev_label = "Marathi" if requested_language == "mr" else "Hindi"
        if latin_count >= 8:
            return f"Mixed ({dev_label} + English)"
        return dev_label

    if counts:
        primary_script = max(counts, key=counts.get)
        if latin_count >= 8:
            return f"Mixed ({primary_script} + English)"
        return primary_script

    # Pure Latin text: check transliterated Tamil/Hindi code-switching
    if tanglish_hits >= 2 and latin_count > 0:
        return "Mixed (Tamil + English)"
    if hinglish_hits >= 2 and latin_count > 0:
        return "Mixed (Hindi + English)"

    if requested_language != "auto" and requested_language in LANGUAGE_CODE_MAP:
        return LANGUAGE_CODE_MAP[requested_language]

    return "English"
