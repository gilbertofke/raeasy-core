"""First tests for raeasy-core. Standard library only (unittest)."""

import dataclasses
import unittest

from raeasy_core.events import Event, EventType, new_event
from raeasy_core.settings import Settings, load_settings
from raeasy_core.synthetic import generate_events


class SettingsTests(unittest.TestCase):
    def test_defaults(self):
        s = load_settings({})
        self.assertEqual(s.ollama_host, "http://127.0.0.1:11434")
        self.assertEqual(s.model, "llama3.2:3b")
        self.assertEqual(s.seed, 42)
        self.assertEqual(s.log_level, "INFO")

    def test_overrides(self):
        s = load_settings({
            "RAEASY_SEED": "7",
            "RAEASY_MODEL": " qwen2.5:3b ",
            "RAEASY_OLLAMA_HOST": "http://localhost:11434/",
            "RAEASY_LOG_LEVEL": "debug",
        })
        self.assertEqual(s.seed, 7)
        self.assertEqual(s.model, "qwen2.5:3b")
        self.assertEqual(s.ollama_host, "http://localhost:11434")
        self.assertEqual(s.log_level, "DEBUG")

    def test_bad_seed_text(self):
        with self.assertRaises(ValueError):
            load_settings({"RAEASY_SEED": "abc"})

    def test_negative_seed(self):
        with self.assertRaises(ValueError):
            load_settings({"RAEASY_SEED": "-1"})

    def test_bad_log_level(self):
        with self.assertRaises(ValueError):
            load_settings({"RAEASY_LOG_LEVEL": "LOUD"})

    def test_bad_host(self):
        with self.assertRaises(ValueError):
            load_settings({"RAEASY_OLLAMA_HOST": "127.0.0.1:11434"})

    def test_settings_are_frozen(self):
        s = Settings()
        with self.assertRaises(dataclasses.FrozenInstanceError):
            s.seed = 1


class EventTests(unittest.TestCase):
    def make(self):
        return new_event(
            EventType.MESSAGE_RECEIVED,
            tenant_id="demo-sacco",
            source="synthetic",
            payload={"text": "hello"},
            event_id="evt-test-1",
            occurred_at="2026-12-01T08:00:00+00:00",
        )

    def test_json_round_trip(self):
        event = self.make()
        self.assertEqual(Event.from_json(event.to_json()), event)

    def test_json_is_stable(self):
        self.assertEqual(self.make().to_json(), self.make().to_json())

    def test_rejects_naive_timestamp(self):
        with self.assertRaises(ValueError):
            new_event(EventType.MESSAGE_RECEIVED, "t", "s", {}, occurred_at="2026-12-01T08:00:00")

    def test_rejects_empty_tenant(self):
        with self.assertRaises(ValueError):
            new_event(EventType.MESSAGE_RECEIVED, "  ", "s", {})

    def test_rejects_unserializable_payload(self):
        with self.assertRaises(ValueError):
            new_event(EventType.MESSAGE_RECEIVED, "t", "s", {"bad": object()})

    def test_rejects_missing_fields(self):
        with self.assertRaises(ValueError):
            Event.from_dict({"event_id": "x"})

    def test_rejects_unknown_event_type(self):
        data = self.make().to_dict()
        data["event_type"] = "message.invented"
        with self.assertRaises(ValueError):
            Event.from_dict(data)


class SyntheticTests(unittest.TestCase):
    def test_same_seed_same_output(self):
        a = [e.to_json() for e in generate_events(30, seed=42)]
        b = [e.to_json() for e in generate_events(30, seed=42)]
        self.assertEqual(a, b)

    def test_different_seed_different_output(self):
        a = [e.to_json() for e in generate_events(30, seed=42)]
        b = [e.to_json() for e in generate_events(30, seed=43)]
        self.assertNotEqual(a, b)

    def test_count_and_type(self):
        events = generate_events(12, seed=1)
        self.assertEqual(len(events), 12)
        for e in events:
            self.assertEqual(e.event_type, EventType.MESSAGE_RECEIVED)
            self.assertEqual(e.tenant_id, "demo-sacco")

    def test_every_label_appears_in_text(self):
        for e in generate_events(200, seed=42):
            text = e.payload["text"]
            for value in e.payload["labels"].values():
                self.assertIn(value, text)

    def test_some_messages_have_no_personal_details(self):
        events = generate_events(200, seed=42)
        self.assertTrue(any(not e.payload["labels"] for e in events))

    def test_only_fake_email_domain(self):
        for e in generate_events(200, seed=42):
            email = e.payload["labels"].get("email")
            if email:
                self.assertTrue(email.endswith("@example.com"))

    def test_count_must_be_positive(self):
        with self.assertRaises(ValueError):
            generate_events(0, seed=1)


if __name__ == "__main__":
    unittest.main()
