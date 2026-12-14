"""Synthetic sales-call transcripts for raeasy-core. Standard library only.

Everything here is invented. People, companies and competitors are fictional,
and any match with a real one is coincidence. Phone numbers use ranges set aside
for fiction (US 555-01xx, UK Ofcom drama ranges, Australian ACMA ranges). Card
numbers are public test numbers and IBANs are public example numbers.

Some calls include sensitive details on purpose, so the leak check has something
to find. Seeded, so the same seed always gives the same file.
"""

from __future__ import annotations

import argparse
import random
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List

from raeasy.contracts import Event, EventType, new_event

TENANT = "demo-revops"

FIRST = [
    "Sarah", "Daniel", "Priya", "Mateo", "Aisha", "Liam", "Chloe", "Rohan", "Ingrid",
    "Tomasz", "Fatima", "Oliver", "Yuki", "Hannah", "Marcus", "Elena", "Kofi", "Sofia",
    "Callum", "Nadia", "Henrik", "Amara", "Jamal", "Lucia", "Ewan", "Zainab", "Pieter",
    "Imogen", "Dmitri", "Leila",
]
LAST = [
    "Mitchell", "Okafor", "Patel", "Schneider", "Nguyen", "Fitzgerald", "Larsen",
    "Moreau", "Castillo", "Hughes", "Kowalski", "Abdi", "Sinclair", "Takahashi",
    "Brennan", "Haddad", "Whitfield", "Novak", "Adeyemi", "Lindqvist", "Ferreira",
    "Barnes", "Rossi", "Khalil", "Walsh", "Dubois", "Ito", "Mensah", "Gallagher",
    "O'Neill", "Al-Farsi", "de la Cruz", "Van der Berg",
]
COMPANY_A = ["Brightfield", "Kestrel", "Larkspur", "Ashgrove", "Copperline", "Tidewater",
             "Halcyon", "Marlow", "Quillon", "Sablewood"]
COMPANY_B = ["Logistics", "Software", "Partners", "Health", "Systems", "Media", "Energy", "Labs"]
COMPETITORS = ["CallPilot", "Orbitly", "Signalwise", "Dealhawk"]
ROLES = ["VP of Sales", "Head of Revenue Operations", "Founder", "Sales Director"]
PAINS = [
    ("our reps spend hours retyping call notes into the CRM", "manual_crm_entry"),
    ("we pay for a call tool per seat and half the team barely uses it", "seat_cost"),
    ("our legal team will not let customer calls go to a public AI tool", "data_privacy"),
    ("managers cannot see why deals slip because the notes are patchy", "deal_visibility"),
]
NEXT_STEPS = [
    ("book a demo on Thursday", "demo"),
    ("send three anonymized transcripts for a trial run", "sample_run"),
    ("loop in the finance lead next week", "involve_finance"),
    ("send a written quote by Friday", "quote"),
]

CARDS = ["4111 1111 1111 1111", "5555 5555 5555 4444", "3782 822463 10005", "4012 8888 8888 1881"]
IBANS = ["GB82 WEST 1234 5698 7654 32", "DE89 3704 0044 0532 0130 00",
         "FR14 2004 1010 0505 0001 3M02 606", "NL91 ABNA 0417 1643 00",
         "ES91 2100 0418 4502 0005 1332"]
DIGIT_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]


def _person(rng: random.Random) -> Dict[str, str]:
    first, last = rng.choice(FIRST), rng.choice(LAST)
    return {"first": first, "last": last, "full": first + " " + last}


def _email(person: Dict[str, str], company: str) -> str:
    local = person["first"].lower() + "." + person["last"].lower().replace(" ", "").replace("'", "")
    return local + "@" + company.lower().replace(" ", "") + ".example"


def _us_phone(rng: random.Random) -> str:
    n = "01" + str(rng.randint(0, 9)) + str(rng.randint(0, 9))
    return rng.choice(["(415) 555-" + n, "415-555-" + n, "+1 415 555 " + n])


def _uk_phone(rng: random.Random) -> str:
    n = str(rng.randint(100, 999))
    return rng.choice(["07700 900" + n, "+44 7700 900" + n, "020 7946 0" + n])


def _au_phone(rng: random.Random) -> str:
    n = str(rng.randint(6, 9))
    return rng.choice(["0491 570 15" + n, "+61 491 570 15" + n])


def _ssn(rng: random.Random) -> str:
    return "%03d-%02d-%04d" % (rng.randint(100, 665), rng.randint(1, 99), rng.randint(1, 9999))


def _ni(rng: random.Random) -> str:
    letters = "ABCEGHJKLMNPRSTWXYZ"
    prefix = rng.choice(letters) + rng.choice(letters)
    if prefix in {"BG", "GB", "NK", "KN", "TN", "NT", "ZZ"}:
        prefix = "AB"
    digits = "%06d" % rng.randint(0, 999999)
    return prefix + " " + digits[:2] + " " + digits[2:4] + " " + digits[4:] + " " + rng.choice("ABCD")


REGIONS: Dict[str, Dict[str, Any]] = {
    "US": {"currency": "USD", "phone": _us_phone, "money": ["${:,}", "${}k"], "extra": "ssn"},
    "UK": {"currency": "GBP", "phone": _uk_phone, "money": ["\u00a3{:,}", "\u00a3{}k"], "extra": "ni"},
    "AU": {"currency": "AUD", "phone": _au_phone, "money": ["A${:,}", "{:,} Australian dollars"], "extra": "dob"},
    "DE": {"currency": "EUR", "phone": None, "money": ["\u20ac{:,}", "{:,} euros"], "extra": "iban"},
    "FR": {"currency": "EUR", "phone": None, "money": ["\u20ac{:,}", "{:,} euros"], "extra": "iban"},
    "NL": {"currency": "EUR", "phone": None, "money": ["\u20ac{:,}", "{:,} euros"], "extra": "card"},
    "ES": {"currency": "EUR", "phone": None, "money": ["\u20ac{:,}", "{:,} euros"], "extra": "iban"},
}
ORDER = ["US", "UK", "AU", "DE", "US", "UK", "FR", "AU", "NL", "ES"]


def _money(rng: random.Random, region: Dict[str, Any], amount: int) -> str:
    template = rng.choice(region["money"])
    if template.endswith("k"):
        return template.format(amount // 1000)
    return template.format(amount)


def _spoken(digits: str) -> str:
    out: List[str] = []
    for index, char in enumerate(digits, start=1):
        word = DIGIT_WORDS[int(char)]
        if index % 3 == 0 and index != len(digits):
            word += ","
        out.append(word)
    return " ".join(out)


def make_call(rng: random.Random, index: int) -> Dict[str, Any]:
    code = ORDER[index % len(ORDER)]
    region = REGIONS[code]
    rep, prospect, colleague = _person(rng), _person(rng), _person(rng)
    company = rng.choice(COMPANY_A) + " " + rng.choice(COMPANY_B)
    role = rng.choice(ROLES)
    pain_text, pain = rng.choice(PAINS)
    competitor = rng.choice(COMPETITORS)
    step_text, step = rng.choice(NEXT_STEPS)
    amount = rng.randrange(12000, 150001, 1000)

    labels: Dict[str, List[str]] = {
        "name": [rep["full"], prospect["full"], colleague["full"]],
        "first_name": [rep["first"], prospect["first"], colleague["first"]],
        "email": [_email(prospect, company)],
    }
    lines = [
        "Rep: Hi, this is " + rep["full"] + ", thanks for making time today.",
        "Prospect: Hi " + rep["first"] + ", I'm " + prospect["full"] + ", " + role + " at " + company + ".",
        "Rep: Great to meet you, " + prospect["first"] + ". What made you reply?",
        "Prospect: Honestly, " + pain_text + ".",
        "Rep: Are you using anything for call notes today?",
        "Prospect: We tried " + competitor + " but it did not stick.",
        "Prospect: We have set aside about " + _money(rng, region, amount) + " for this.",
        "Prospect: " + colleague["full"] + " signs off on anything like this, so "
        + colleague["first"] + " should join the next call.",
        "Prospect: You can email me at " + labels["email"][0] + ".",
    ]
    if region["phone"] is not None:
        phone = region["phone"](rng)
        if index % 6 == 5:
            digits = "".join(ch for ch in phone if ch.isdigit())
            spoken = _spoken(digits)
            labels["phone_spoken"] = [spoken]
            lines.append("Prospect: My direct line is " + spoken + ".")
        else:
            labels["phone"] = [phone]
            lines.append("Prospect: My direct line is " + phone + ".")

    extra = region["extra"]
    if index % 3 != 0:
        if extra == "ssn":
            value = _ssn(rng)
            labels["ssn"] = [value]
            lines.append("Prospect: For the pilot paperwork my SSN is " + value + ".")
        elif extra == "ni":
            value = _ni(rng)
            labels["national_insurance"] = [value]
            lines.append("Prospect: My national insurance number is " + value + ".")
        elif extra == "dob":
            value = "%d March %d" % (rng.randint(1, 28), rng.randint(1960, 1995))
            labels["date_of_birth"] = [value]
            lines.append("Prospect: My date of birth is " + value + ".")
        elif extra == "iban":
            value = rng.choice(IBANS)
            labels["iban"] = [value]
            lines.append("Prospect: Payments go to " + value + ".")
        elif extra == "card":
            value = rng.choice(CARDS)
            labels["card"] = [value]
            lines.append("Prospect: The company card is " + value + ".")
    lines.append("Rep: Let's " + step_text + ".")

    return {
        "text": "\n".join(lines),
        "labels": labels,
        "expected": {
            "pain": pain,
            "competitor": competitor,
            "decision_maker_role": role,
            "budget_amount": str(Decimal(amount)),
            "budget_currency": region["currency"],
            "next_step": step,
        },
        "region": code,
    }


def generate_events(count: int = 50, seed: int = 42) -> List[Event]:
    rng = random.Random(seed)
    start = datetime(2026, 12, 1, 8, 0, tzinfo=timezone.utc)
    events: List[Event] = []
    for index in range(count):
        events.append(
            new_event(
                EventType.MESSAGE_RECEIVED,
                TENANT,
                "synthetic",
                make_call(rng, index),
                event_id="evt-revops-%d-%05d" % (seed, index),
                occurred_at=(start + timedelta(minutes=7 * index)).isoformat(),
            )
        )
    return events


def main() -> None:
    parser = argparse.ArgumentParser(description="Write synthetic sales-call events.")
    parser.add_argument("--count", type=int, default=50)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default="data/synthetic/revops_calls.jsonl")
    args = parser.parse_args()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="\n") as handle:
        for event in generate_events(args.count, args.seed):
            handle.write(event.to_json() + "\n")
    print("wrote " + str(args.count) + " events to " + str(out))


if __name__ == "__main__":
    main()
