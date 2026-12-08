"""Unit tests for audit logging (app/audit_logger.py) and governed flow."""

import tempfile
import unittest
from pathlib import Path

from app.assistant import GovernedSupportAssistant
from app.audit_logger import (
    EVENT_AI_RESPONSE_GENERATED,
    EVENT_GOVERNANCE_CONTROL_TRIGGERED,
    EVENT_HUMAN_REVIEW_REQUESTED,
    EVENT_PII_MASKED,
    EVENT_USER_REQUEST_RECEIVED,
    AuditLogger,
)


class TestAuditLogging(unittest.TestCase):
    def test_records_required_events_and_redacts_secrets(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / "audit.log"
            logger = AuditLogger(str(log_path))

            logger.log_event(
                EVENT_USER_REQUEST_RECEIVED,
                "req-1",
                {"api_key": "sk-secret-123", "password": "hunter2", "message_length": 20},
            )
            logger.log_event(EVENT_PII_MASKED, "req-1", {"detected_types": ["EMAIL"]})
            logger.log_event(EVENT_GOVERNANCE_CONTROL_TRIGGERED, "req-1", {"control": "PII_MASKING"})

            events = logger.read_events()
            self.assertEqual(len(events), 3)
            self.assertEqual(events[0]["event_type"], EVENT_USER_REQUEST_RECEIVED)
            self.assertIn("timestamp", events[0])
            self.assertEqual(events[0]["details"]["api_key"], "[REDACTED]")
            self.assertEqual(events[0]["details"]["password"], "[REDACTED]")
            self.assertEqual(events[0]["details"]["message_length"], 20)

    def test_assistant_logs_full_governance_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / "audit.log"
            logger = AuditLogger(str(log_path))
            assistant = GovernedSupportAssistant(
                audit_logger=logger,
                model_fn=lambda prompt: f"Echo: {prompt}",
            )

            # Case 1: PII masked + AI response generated
            res1 = assistant.handle_request("Email me at test@example.com about shipping.")
            self.assertIn("[AI-Generated Response]", str(res1["response"]))
            self.assertNotIn("test@example.com", str(res1["masked_input"]))

            # Case 2: Human review triggered
            res2 = assistant.handle_request("Should this customer receive a loan?")
            self.assertEqual(res2["status"], "PENDING_REVIEW")
            self.assertEqual(res2["response"], "This request requires human review.")

            recorded_types = [e["event_type"] for e in logger.read_events()]
            for expected in (
                EVENT_USER_REQUEST_RECEIVED,
                EVENT_PII_MASKED,
                EVENT_HUMAN_REVIEW_REQUESTED,
                EVENT_AI_RESPONSE_GENERATED,
                EVENT_GOVERNANCE_CONTROL_TRIGGERED,
            ):
                self.assertIn(expected, recorded_types)


if __name__ == "__main__":
    unittest.main()
