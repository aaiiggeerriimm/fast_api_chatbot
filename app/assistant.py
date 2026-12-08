"""Customer support AI assistant integrated with governance controls."""

import os
import uuid
from typing import Callable, Dict, Optional

from app.audit_logger import (
    EVENT_AI_RESPONSE_GENERATED,
    EVENT_GOVERNANCE_CONTROL_TRIGGERED,
    EVENT_HUMAN_REVIEW_REQUESTED,
    EVENT_PII_MASKED,
    EVENT_USER_REQUEST_RECEIVED,
    AuditLogger,
)
from app.human_review import ReviewStatus, create_review_ticket, evaluate_human_review
from app.privacy import detect_and_mask_pii

TRANSPARENCY_PREFIX = "[AI-Generated Response] "


def _default_model_call(masked_prompt: str) -> str:
    """Call OpenAI if OPENAI_API_KEY is configured, otherwise return a safe fallback."""
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        try:
            import openai  # type: ignore

            client = openai.OpenAI(api_key=api_key)
            completion = client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a helpful corporate customer support assistant. "
                            "Do not fabricate policies or make unauthorized financial commitments."
                        ),
                    },
                    {"role": "user", "content": masked_prompt},
                ],
            )
            return completion.choices[0].message.content or ""
        except Exception:
            pass

    return (
        "Thank you for contacting support. We received your inquiry and our team "
        "is happy to assist you with your account or product question."
    )


class GovernedSupportAssistant:
    """Wraps an AI chat model with PII masking, human oversight, and audit logging."""

    def __init__(
        self,
        audit_logger: Optional[AuditLogger] = None,
        model_fn: Optional[Callable[[str], str]] = None,
    ) -> None:
        self.audit_logger = audit_logger or AuditLogger()
        self.model_fn = model_fn or _default_model_call

    def handle_request(self, user_message: str) -> Dict[str, object]:
        """Process a customer support message through all governance controls."""
        request_id = str(uuid.uuid4())

        # 1. Log receipt of request (without raw PII or secrets)
        self.audit_logger.log_event(
            EVENT_USER_REQUEST_RECEIVED,
            request_id,
            {"message_length": len(user_message)},
        )

        # 2. PII Detection & Masking
        pii_result = detect_and_mask_pii(user_message)
        masked_message = str(pii_result["masked_text"])
        if pii_result["pii_detected"]:
            self.audit_logger.log_event(
                EVENT_PII_MASKED,
                request_id,
                {"detected_types": pii_result["detected_types"]},
            )
            self.audit_logger.log_event(
                EVENT_GOVERNANCE_CONTROL_TRIGGERED,
                request_id,
                {"control": "PII_MASKING"},
            )

        # 3. Human Oversight check
        review_result = evaluate_human_review(masked_message)
        if review_result["requires_review"]:
            ticket = create_review_ticket(
                request_id,
                masked_message,
                review_result["reason"],  # type: ignore[arg-type]
            )
            self.audit_logger.log_event(
                EVENT_HUMAN_REVIEW_REQUESTED,
                request_id,
                {
                    "status": ReviewStatus.PENDING_REVIEW.value,
                    "reason": review_result["reason"],
                },
            )
            self.audit_logger.log_event(
                EVENT_GOVERNANCE_CONTROL_TRIGGERED,
                request_id,
                {"control": "HUMAN_OVERSIGHT"},
            )
            return {
                "request_id": request_id,
                "status": ReviewStatus.PENDING_REVIEW.value,
                "response": review_result["response"],
                "masked_input": masked_message,
                "review_ticket": ticket,
            }

        # 4. Generate AI response with transparency notice
        raw_ai_response = self.model_fn(masked_message)
        final_response = f"{TRANSPARENCY_PREFIX}{raw_ai_response}"

        self.audit_logger.log_event(
            EVENT_AI_RESPONSE_GENERATED,
            request_id,
            {"response_length": len(final_response)},
        )

        return {
            "request_id": request_id,
            "status": ReviewStatus.APPROVED_AUTO.value,
            "response": final_response,
            "masked_input": masked_message,
            "review_ticket": None,
        }
