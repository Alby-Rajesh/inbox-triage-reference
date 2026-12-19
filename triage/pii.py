"""Mask personal identifiers before text goes anywhere else (a model, a log, a reply)."""
import re

# Aadhaar: 12 digits, usually written 4-4-4 with spaces or hyphens.
AADHAAR = re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")
# Indian mobile numbers, with or without +91 / 0 prefix.
PHONE = re.compile(r"(?:\+91[\s-]?|\b0)?\b[6-9]\d{4}[\s-]?\d{5}\b")
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")


def redact(text: str) -> tuple[str, list[str]]:
    """Return (masked_text, kinds_found). Aadhaar runs first so its digits are not read as a phone."""
    found = []
    for kind, pattern, mask in (
        ("aadhaar", AADHAAR, "[AADHAAR REMOVED]"),
        ("phone", PHONE, "[PHONE REMOVED]"),
        ("email", EMAIL, "[EMAIL REMOVED]"),
    ):
        text, n = pattern.subn(mask, text)
        if n:
            found.append(kind)
    return text, found
