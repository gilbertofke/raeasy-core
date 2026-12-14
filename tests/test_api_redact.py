import unittest
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from raeasy.api import create_app
from raeasy.settings import Settings

EMAIL = "jane@example.com"


def _no_model(*args, **kwargs):
    raise AssertionError("the model must not be called by /redact")


class RedactEndpointTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.crm = Path(tmp.name) / "crm.jsonl"
        self.meter = Path(tmp.name) / "meter.jsonl"
        app = create_app(Settings(), generate_fn=_no_model, version_fn=lambda s: "test",
                         crm_path=self.crm, meter_path=self.meter)
        self.client = TestClient(app)

    def post(self, body):
        return self.client.post("/redact", json=body)

    def test_masks_and_counts(self):
        r = self.post({"text": "Mail " + EMAIL + " now."})
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertNotIn(EMAIL, data["text"])
        self.assertEqual(data["counts"].get("EMAIL"), 1)

    def test_original_not_in_response(self):
        r = self.post({"text": "Mail " + EMAIL + " now."})
        self.assertNotIn(EMAIL, r.text)

    def test_seconds_is_a_decimal_string(self):
        data = self.post({"text": "hello"}).json()
        self.assertIsInstance(data["seconds"], str)
        Decimal(data["seconds"])

    def test_empty_text_rejected(self):
        self.assertEqual(self.post({"text": "   "}).status_code, 422)

    def test_missing_text_rejected(self):
        self.assertEqual(self.post({}).status_code, 422)

    def test_non_string_rejected(self):
        self.assertEqual(self.post({"text": 5}).status_code, 422)

    def test_too_long_rejected(self):
        self.assertEqual(self.post({"text": "a" * 100001}).status_code, 422)

    def test_no_model_and_no_files(self):
        self.assertEqual(self.post({"text": "Mail " + EMAIL}).status_code, 200)
        self.assertFalse(self.crm.exists())
        self.assertFalse(self.meter.exists())


if __name__ == "__main__":
    unittest.main()
