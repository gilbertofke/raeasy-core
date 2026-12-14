"""Tests for the metering related settings. Standard library only (unittest)."""

import unittest
from decimal import Decimal

from raeasy.settings import load_settings


class MeteringSettingsTests(unittest.TestCase):
    def test_defaults(self):
        s = load_settings({})
        self.assertEqual(s.model_backend, "cpu")
        self.assertEqual(s.hardware_label, "unlabelled")
        self.assertEqual(s.hourly_rate, Decimal("0"))

    def test_overrides(self):
        s = load_settings({
            "RAEASY_MODEL_BACKEND": " GPU ",
            "RAEASY_HARDWARE_LABEL": " Test rig, 1 GPU ",
            "RAEASY_HOURLY_RATE": "0.35",
        })
        self.assertEqual(s.model_backend, "gpu")
        self.assertEqual(s.hardware_label, "Test rig, 1 GPU")
        self.assertEqual(s.hourly_rate, Decimal("0.35"))

    def test_rate_is_exact_decimal(self):
        s = load_settings({"RAEASY_HOURLY_RATE": "0.10"})
        self.assertEqual(s.hourly_rate * 3, Decimal("0.30"))

    def test_bad_backend(self):
        with self.assertRaises(ValueError):
            load_settings({"RAEASY_MODEL_BACKEND": "tpu"})

    def test_blank_hardware_label(self):
        with self.assertRaises(ValueError):
            load_settings({"RAEASY_HARDWARE_LABEL": "   "})

    def test_rate_not_a_number(self):
        with self.assertRaises(ValueError):
            load_settings({"RAEASY_HOURLY_RATE": "abc"})

    def test_negative_rate(self):
        with self.assertRaises(ValueError):
            load_settings({"RAEASY_HOURLY_RATE": "-1"})

    def test_rate_must_be_finite(self):
        for bad in ("NaN", "Infinity"):
            with self.assertRaises(ValueError):
                load_settings({"RAEASY_HOURLY_RATE": bad})


if __name__ == "__main__":
    unittest.main()
