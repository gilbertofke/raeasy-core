"""Measure name masking on hand-written sentences that do not come from the generator.

Each case is (text, names that must be masked, phrases that must survive).
All names are invented. Run: python scripts/handwritten_names.py
"""
import re

from raeasy.redact import redact_text

CASES = [
    ("Thanks Gareth, that is helpful.", ["Gareth"], []),
    ("You should talk to Bronwyn Hale about the budget.", ["Bronwyn", "Hale"], []),
    ("Tunde Balogun owns the CRM decision on our side.", ["Tunde", "Balogun"], ["CRM"]),
    ("Can we loop in Rashida before Friday?", ["Rashida"], ["Friday"]),
    ("Our CFO, Wei Chen, will need to approve it.", ["Wei", "Chen"], ["CFO"]),
    ("I will ask Anneliese to send the contract.", ["Anneliese"], []),
    ("Jorge from procurement has the final say.", ["Jorge"], []),
    ("cc Ngozi on the follow up please.", ["Ngozi"], []),
    ("Stefan Brandt and Keiko Mori both attended the last demo.",
     ["Stefan", "Brandt", "Keiko", "Mori"], []),
    ("Hi Marisol, good to see you again.", ["Marisol"], []),
    ("Idris usually signs off on anything above that amount.", ["Idris"], []),
    ("My colleague Colm Reilly handles our renewals.", ["Colm", "Reilly"], []),
    ("Thandiwe will join us on the next call.", ["Thandiwe"], []),
    ("Please send it to Vikram Rao directly.", ["Vikram", "Rao"], []),
    ("Greta mentioned that your team switched tools last quarter.", ["Greta"], []),
    ("Samir is the person who decides on vendors.", ["Samir"], []),
    ("I spoke with Lorraine Fox yesterday and she liked the pricing.",
     ["Lorraine", "Fox"], []),
    ("Yusuf and I are evaluating three options.", ["Yusuf"], []),
    ("The Head of Revenue Operations will decide.", [], ["Head of Revenue Operations"]),
    ("We tried CallPilot but it did not stick.", [], ["CallPilot"]),
    ("Tidewater Logistics is our largest client.", [], ["Tidewater Logistics"]),
    ("Monday works for the demo, or Thursday afternoon.", [], ["Monday", "Thursday"]),
    ("Our Sales Director wants a demo in March.", [], ["Sales Director", "March"]),
    ("Salesforce and HubSpot both came up.", [], ["Salesforce", "HubSpot"]),
    ("Will the team use it? Mark the date for June.", [], ["Will", "Mark", "June"]),
]


def main():
    names_total = names_leaked = keeps_total = keeps_lost = 0
    for text, names, keeps in CASES:
        out = redact_text(text).text
        leaked = [n for n in names if re.search(r"\b" + re.escape(n) + r"\b", out)]
        lost = [k for k in keeps if k not in out]
        names_total += len(names)
        names_leaked += len(leaked)
        keeps_total += len(keeps)
        keeps_lost += len(lost)
        if leaked or lost:
            print("MISS" if leaked else "OVER", "|", out, "|", leaked or "", lost or "")
    print("names leaked:", names_leaked, "of", names_total)
    print("phrases wrongly masked:", keeps_lost, "of", keeps_total)
    print("sentences:", len(CASES), "(hand-written, invented names, not the generator)")


if __name__ == "__main__":
    main()
