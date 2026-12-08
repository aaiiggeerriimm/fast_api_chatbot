"""Unit tests for PII protection (app/privacy.py)."""

import unittest

from app.privacy import detect_and_mask_pii, mask_pii


class TestPrivacyMasking(unittest.TestCase):
    def test_masks_email_and_international_phone(self) -> None:
        raw = "My name is John. Contact me at john@example.com or +123456789."
        expected = "My name is John. Contact me at [EMAIL] or [PHONE]."
        self.assertEqual(mask_pii(raw), expected)

    def test_masks_us_formatted_phone_and_multiple_emails(self) -> None:
        raw = "Reach alice.smith@corp.org or bob@company.co.uk at (555) 123-4567."
        result = detect_and_mask_pii(raw)
        self.assertTrue(result["pii_detected"])
        self.assertEqual(result["detected_types"], ["EMAIL", "PHONE"])
        self.assertEqual(
            result["masked_text"],
            "Reach [EMAIL] or [EMAIL] at [PHONE].",
        )

    def test_no_pii_leaves_text_unchanged(self) -> None:
        raw = "Where can I find my order #1234 from 2026?"
        result = detect_and_mask_pii(raw)
        self.assertFalse(result["pii_detected"])
        self.assertEqual(result["detected_types"], [])
        self.assertEqual(result["masked_text"], raw)


if __name__ == "__main__":
    unittest.main()
