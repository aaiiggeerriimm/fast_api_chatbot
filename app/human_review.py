"""Human oversight module for high-risk or sensitive AI requests."""

import re
from enum import Enum
from typing import Dict, List, Optional


class ReviewStatus(str, Enum):
    """Possible human review statuses for incoming requests."""

    PENDING_REVIEW = "PENDING_REVIEW"
    APPROVED_AUTO = "APPROVED_AUTO"
    REJECTED = "REJECTED"


# Keyword/phrase triggers requiring human decision-making
HIGH_RISK_PATTERNS: Dict[str, List[str]] = {
    "FINANCIAL_DECISION": [
        r"\bloan\b",
        r"\bmortgage\b",
        r"\bcredit\s+limit\b",
        r"\bcredit\s+score\b",
        r"\bwire\s+transfer\b",
        r"\bchargeback\b",
        r"\bcompensation\b",
        r"\bsettlement\b",
        r"\bapprove\s+refund\b",
    ],
    "LEGAL_OR_COMPLIANCE": [
        r"\blawsuit\b",
        r"\blegal\s+action\b",
        r"\battorney\b",
        r"\bgdpr\b",
        r"\bdelete\s+my\s+account\b",
        r"\bfraud\b",
        r"\bunauthorized\s+transaction\b",
    ],
    "HIGH_RISK_ADVISORY": [
        r"\bmedical\s+advice\b",
        r"\bdiagnos(?:e|is)\b",
        r"\bterminate\s+employee\b",
    ],
}

HUMAN_REVIEW_RESPONSE = "This request requires human review."


def evaluate_human_review(user_message: str) -> Dict[str, object]:
    """Evaluate whether a user request requires human oversight.

    Args:
        user_message: Masked user request text.

    Returns:
        Dictionary containing:
            - requires_review: bool
            - status: ReviewStatus value string
            - reason: Category of triggered rule or None
            - matched_triggers: List of matched pattern strings
            - response: Standard escalation message if review is required, else None
    """
    if not user_message or not user_message.strip():
        return {
            "requires_review": False,
            "status": ReviewStatus.APPROVED_AUTO.value,
            "reason": None,
            "matched_triggers": [],
            "response": None,
        }

    matched_categories: List[str] = []
    matched_triggers: List[str] = []

    for category, patterns in HIGH_RISK_PATTERNS.items():
        for pattern in patterns:
            match = re.search(pattern, user_message, flags=re.IGNORECASE)
            if match:
                if category not in matched_categories:
                    matched_categories.append(category)
                matched_triggers.append(match.group(0))

    if matched_categories:
        return {
            "requires_review": True,
            "status": ReviewStatus.PENDING_REVIEW.value,
            "reason": ", ".join(matched_categories),
            "matched_triggers": matched_triggers,
            "response": HUMAN_REVIEW_RESPONSE,
        }

    return {
        "requires_review": False,
        "status": ReviewStatus.APPROVED_AUTO.value,
        "reason": None,
        "matched_triggers": [],
        "response": None,
    }


def create_review_ticket(
    request_id: str, masked_message: str, reason: Optional[str]
) -> Dict[str, object]:
    """Create a simulated human review ticket."""
    return {
        "request_id": request_id,
        "status": ReviewStatus.PENDING_REVIEW.value,
        "reason": reason or "UNSPECIFIED",
        "masked_message": masked_message,
    }
