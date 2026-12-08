"""Unit tests for human oversight (app/human_review.py)."""

import unittest

from app.human_review import (
    HUMAN_REVIEW_RESPONSE,
    ReviewStatus,
    create_review_ticket,
    evaluate_human_review,
)


class TestHumanOversight(unittest.TestCase):
    def test_loan_request_triggers_pending_review(self) -> None:
        result = evaluate_human_review("Should this customer receive a loan?")
        self.assertTrue(result["requires_review"])
        self.assertEqual(result["status"], ReviewStatus.PENDING_REVIEW.value)
        self.assertEqual(result["response"], HUMAN_REVIEW_RESPONSE)
        self.assertIn("FINANCIAL_DECISION", str(result["reason"]))

    def test_legal_request_triggers_pending_review(self) -> None:
        result = evaluate_human_review("I am filing a lawsuit for unauthorized transaction.")
        self.assertTrue(result["requires_review"])
        self.assertEqual(result["status"], ReviewStatus.PENDING_REVIEW.value)

    def test_routine_support_query_auto_approved(self) -> None:
        result = evaluate_human_review("How do I reset my account password?")
        self.assertFalse(result["requires_review"])
        self.assertEqual(result["status"], ReviewStatus.APPROVED_AUTO.value)
        self.assertIsNone(result["response"])

    def test_create_review_ticket(self) -> None:
        ticket = create_review_ticket("req-123", "Loan request", "FINANCIAL_DECISION")
        self.assertEqual(ticket["status"], ReviewStatus.PENDING_REVIEW.value)
        self.assertEqual(ticket["request_id"], "req-123")


if __name__ == "__main__":
    unittest.main()
