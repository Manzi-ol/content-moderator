import os
import unittest
from unittest import mock

from app import app
from moderator import DISCLAIMER, moderate

CLEAN = "I disagree with the proposal, but the report you shared is useful. Thanks for the data."
THREAT = "You are an idiot and I will hurt you if you post that again."
SPAM = "Check this out! Buy now at bit.ly/abc123 and double your money!!! Act fast!"
SHOUT = "THIS IS THE BEST THING EVER AND EVERYONE MUST READ IT RIGHT NOW"


class ModeratorTests(unittest.TestCase):
    def test_clean_text_allowed(self):
        result = moderate(CLEAN)
        self.assertEqual(result["action"], "allow")
        self.assertFalse(result["flagged"])
        self.assertEqual(result["severity"], 0)
        self.assertEqual(result["categories"], [])

    def test_threat_blocked(self):
        result = moderate(THREAT)
        self.assertEqual(result["action"], "block")
        self.assertEqual(result["severity"], 95)
        names = [category["name"] for category in result["categories"]]
        self.assertIn("threat", names)
        self.assertIn("harassment", names)

    def test_spam_blocked(self):
        result = moderate(SPAM)
        self.assertEqual(result["action"], "block")
        spam = next(category for category in result["categories"] if category["name"] == "spam")
        self.assertIn("bit.ly", spam["matches"])
        self.assertIn("buy now", spam["matches"])

    def test_shouting_flagged_for_review(self):
        result = moderate(SHOUT)
        self.assertEqual(result["action"], "review")
        self.assertTrue(result["flagged"])
        self.assertIn("shouting", [category["name"] for category in result["categories"]])

    def test_profanity_review(self):
        result = moderate("This update is complete shit and nobody explained why.")
        self.assertEqual(result["action"], "review")
        self.assertIn("profanity", [category["name"] for category in result["categories"]])

    def test_contact_details_flagged(self):
        result = moderate("Send the invoice to manzi@example.com or call +250 700 123 456.")
        names = [category["name"] for category in result["categories"]]
        self.assertIn("personal_info", names)

    def test_severities_are_bounded(self):
        for text in (CLEAN, THREAT, SPAM, SHOUT):
            result = moderate(text)
            self.assertGreaterEqual(result["severity"], 0)
            self.assertLessEqual(result["severity"], 100)
            for category in result["categories"]:
                self.assertGreaterEqual(category["severity"], 0)
                self.assertLessEqual(category["severity"], 100)

    def test_empty_text_rejected(self):
        with self.assertRaises(ValueError):
            moderate("   ")

    def test_long_text_rejected(self):
        with self.assertRaises(ValueError):
            moderate("word " * 5000)

    def test_disclaimer_always_present(self):
        self.assertEqual(moderate(CLEAN)["disclaimer"], DISCLAIMER)

    def test_reasons_match_categories(self):
        result = moderate(THREAT)
        self.assertTrue(result["reasons"])
        self.assertEqual(len(result["reasons"]), len(result["categories"]))


class ModeratorApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_index_loads(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Content Moderator", response.data)

    def test_rules_endpoint(self):
        data = self.client.get("/api/rules").get_json()
        self.assertIn("threats", data)
        self.assertIn("spam_phrases", data)
        self.assertTrue(data["profanity"])

    def test_moderate_endpoint(self):
        response = self.client.post("/api/moderate", json={"text": SPAM})
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["action"], "block")
        self.assertTrue(data["flagged"])

    def test_empty_text_rejected(self):
        response = self.client.post("/api/moderate", json={"text": ""})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["disclaimer"], DISCLAIMER)

    def test_ai_request_without_key(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            response = self.client.post(
                "/api/moderate", json={"text": CLEAN, "use_ai": True}
            )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertFalse(data["ai_available"])
        self.assertIsNone(data["ai_review"])


if __name__ == "__main__":
    unittest.main()