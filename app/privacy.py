"""PII detection and masking module for AI Governance."""

import re
from typing import Dict, List

# Email pattern
EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)

# Phone pattern: supports international (+123456789, +1-555-123-4567),
# US/local formats ((555) 123-4567, 555-123-4567, 555.123.4567),
# while avoiding short numeric IDs like #1234 or years like 2026.
PHONE_PATTERN = re.compile(
    r"(?<!\w)(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}|\+\d{7,15})(?!\w)"
)


def detect_and_mask_pii(text: str) -> Dict[str, object]:
    """Detect and mask PII (email addresses and phone numbers) in user input.

    Args:
        text: Raw user input string.

    Returns:
        Dictionary containing:
            - masked_text: Text with detected PII replaced by placeholders.
            - pii_detected: Boolean indicating whether any PII was found.
            - detected_types: Sorted list of detected PII categories.
    """
    if not text:
        return {
            "masked_text": text,
            "pii_detected": False,
            "detected_types": [],
        }

    detected_types: List[str] = []
    masked_text = text

    if EMAIL_PATTERN.search(masked_text):
        detected_types.append("EMAIL")
        masked_text = EMAIL_PATTERN.sub("[EMAIL]", masked_text)

    if PHONE_PATTERN.search(masked_text):
        detected_types.append("PHONE")
        masked_text = PHONE_PATTERN.sub("[PHONE]", masked_text)

    return {
        "masked_text": masked_text,
        "pii_detected": len(detected_types) > 0,
        "detected_types": detected_types,
    }


def mask_pii(text: str) -> str:
    """Return text with detected PII masked."""
    return str(detect_and_mask_pii(text)["masked_text"])
