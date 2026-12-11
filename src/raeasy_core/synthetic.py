"""Seeded synthetic data for raeasy-core.

Standard library only. The same seed always produces the same messages.
All names, numbers and codes are invented. Emails use example.com, which is
reserved for documentation, and phone numbers use a fixed fake pattern.

Names follow a common Kenyan pattern: an English first name followed by a
family name. Questions cover the topics a SACCO member typically raises:
membership, registration, loan requirements, loan terms, office location
and self-service through USSD or the mobile app.

The labels block records which fake personal details were placed in each
message. It is ground truth for scoring the privacy scrubber and must never
be read by the scrubber itself.
"""

from __future__ import annotations

import argparse
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from raeasy_core.events import Event, EventType, new_event
from raeasy_core.settings import load_settings

FIRST_NAMES = [
    "John", "Mary", "Peter", "Grace", "James", "Faith", "David", "Esther",
    "Samuel", "Mercy", "Joseph", "Lucy", "Daniel", "Ann", "Brian", "Joyce",
    "Kevin", "Sharon", "Dennis", "Purity",
]
FAMILY_NAMES = [
    "Kamau", "Rotich", "Odhiambo", "Mwangi", "Koech", "Wafula", "Kiprop",
    "Otieno", "Njoroge", "Langat", "Mutua", "Chebet", "Wanjiku", "Achieng",
    "Atieno", "Barasa", "Kiptoo", "Cheruiyot", "Kariuki", "Muthoni",
    "Nyambura", "Naliaka",
]
TOWNS = ["Kericho", "Nakuru", "Eldoret", "Kisumu", "Nairobi", "Nyeri", "Meru", "Kisii"]
LOAN_TYPES = ["development", "emergency", "school fees", "business"]

BASE_TIME = datetime(2026, 12, 1, 8, 0, 0, tzinfo=timezone.utc)
CODE_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ0123456789"
PII_KEYS = ("name", "phone", "member_id", "email", "id_number", "loan_ref", "mpesa_code")

TEMPLATES = [
    ("membership_enquiry",
     "Hello, how do I become a member of the sacco? Is there a minimum age?"),
    ("membership_enquiry",
     "Hi, I am {name}. Can my spouse and I join as members? Please advise."),
    ("registration_requirements",
     "Good morning. What documents do I need to register as a member? I have my ID and passport photos."),
    ("registration_requirements",
     "Hi, this is {name}, ID number {id_number}. How much is the registration fee and how do I pay it?"),
    ("registration_requirements",
     "I paid the registration fee through M-Pesa, code {mpesa_code}. Please confirm it was received. {name}, {phone}."),
    ("loan_requirements",
     "What are the requirements for a {loan_type} loan? I have been saving for {months} months."),
    ("loan_requirements",
     "Hello, I am {name}, member {member_id}. Do I need guarantors for a loan of KES {amount}?"),
    ("loan_terms",
     "What is the interest rate and repayment period for a {loan_type} loan?"),
    ("loan_terms",
     "Can I repay my loan {loan_ref} early without a penalty? Member {member_id}."),
    ("loan_terms",
     "How many times my savings am I allowed to borrow? Please also explain the loan processing fee."),
    ("office_location",
     "Where is your office located? Are you open on Saturdays?"),
    ("office_location",
     "Hi, which branch is nearest to {town}? Please send the location to {phone}."),
    ("self_service_ussd",
     "How do I check my balance using USSD? I am member {member_id}."),
    ("self_service_ussd",
     "Habari, how do I register for the USSD service? My number is {phone}."),
    ("self_service_app",
     "Is there a mobile app for members? How do I download it and log in?"),
    ("self_service_app",
     "I forgot my app password. Please help me reset it. {name}, {email}."),
]


def _make_values(rng: random.Random) -> Dict[str, str]:
    first = rng.choice(FIRST_NAMES)
    last = rng.choice(FAMILY_NAMES)
    return {
        "name": first + " " + last,
        "phone": "0700000" + str(rng.randrange(0, 1000)).zfill(3),
        "member_id": "M" + str(rng.randrange(0, 100000)).zfill(5),
        "email": first.lower() + "." + last.lower() + str(rng.randrange(10, 100)) + "@example.com",
        "id_number": str(rng.randrange(10000000, 40000000)),
        "loan_ref": "LN-" + str(rng.randrange(0, 1000000)).zfill(6),
        "mpesa_code": "".join(rng.choice(CODE_CHARS) for _ in range(10)),
        "amount": str(rng.randrange(5, 501) * 100),
        "months": str(rng.randrange(3, 61)),
        "town": rng.choice(TOWNS),
        "loan_type": rng.choice(LOAN_TYPES),
    }


def generate_events(count: int, seed: int, tenant_id: str = "demo-sacco") -> List[Event]:
    """Build count message.received events. Same seed gives the same events."""
    if count < 1:
        raise ValueError("count must be at least 1")
    rng = random.Random(seed)
    events: List[Event] = []
    for index in range(count):
        intent, template = rng.choice(TEMPLATES)
        values = _make_values(rng)
        text = template.format(**values)
        labels = {key: values[key] for key in PII_KEYS if "{" + key + "}" in template}
        occurred_at = (BASE_TIME + timedelta(minutes=7 * index)).isoformat()
        events.append(
            new_event(
                EventType.MESSAGE_RECEIVED,
                tenant_id=tenant_id,
                source="synthetic",
                payload={"text": text, "intent": intent, "labels": labels},
                event_id="evt-" + str(seed) + "-" + str(index).zfill(5),
                occurred_at=occurred_at,
            )
        )
    return events


def write_jsonl(events: Sequence[Event], path: Path) -> None:
    """Write one event per line. Always LF line endings, so the file is stable."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        for event in events:
            handle.write(event.to_json() + "\n")


def main(argv: Optional[Sequence[str]] = None) -> int:
    settings = load_settings()
    parser = argparse.ArgumentParser(description="Generate synthetic SACCO style messages.")
    parser.add_argument("--count", type=int, default=50)
    parser.add_argument("--seed", type=int, default=settings.seed)
    parser.add_argument("--out", type=Path, default=settings.data_dir / "messages.jsonl")
    args = parser.parse_args(argv)

    events = generate_events(args.count, args.seed)
    write_jsonl(events, args.out)
    print("Wrote " + str(len(events)) + " events to " + str(args.out) + " (seed " + str(args.seed) + ")")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
