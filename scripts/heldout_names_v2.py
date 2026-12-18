"""Second held-out name sentences. Written before any particle or cue change.

Do not tune rules on these. Run them once per design and record the summary
lines only. All names are invented. Run: python scripts/heldout_names_v2.py
"""
import handwritten_names as h

h.CASES = [
    ("Katarzyna Nowak leads the finance team at their end.", ["Katarzyna", "Nowak"], ["finance team"]),
    ("Vivek from procurement sent the revised quote.", ["Vivek"], ["procurement"]),
    ("Siobhan and I walked through the renewal terms.", ["Siobhan"], ["renewal"]),
    ("Please loop in Tomasz on the budget thread.", ["Tomasz"], []),
    ("Oluwaseun said the board will decide in March.", ["Oluwaseun"], ["March"]),
    ("Anneke handles the vendor contracts on their side.", ["Anneke"], []),
    ("Rashida Khan owns the CRM rollout.", ["Rashida", "Khan"], ["CRM rollout"]),
    ("Mei Lin and Farhan Qureshi both joined the call.",
     ["Mei", "Lin", "Farhan", "Qureshi"], []),
    ("Aisha de la Cruz signs off on anything over fifty thousand.", ["Aisha", "Cruz"], []),
    ("Pieter van der Merwe runs operations for them.", ["Pieter", "Merwe"], ["operations"]),
    ("Our contact, Ingrid von Stein, prefers email.", ["Ingrid", "Stein"], []),
    ("Layla al-Hassan is the sponsor on their side.", ["Layla", "Hassan"], []),
    ("Thanks, Daniel, that covers it.", ["Daniel"], []),
    ("Have you spoken to Priya about the discount?", ["Priya"], ["discount"]),
    ("Sofia usually approves anything under that threshold.", ["Sofia"], []),
    ("Joyce Wambui, their head of sales, wants a demo.", ["Joyce", "Wambui"], ["head of sales"]),
    ("We are comparing Hunter Media with CallPilot.", [], ["Hunter Media", "CallPilot"]),
    ("Houston and Manchester are the two pilot sites.", [], ["Houston", "Manchester"]),
    ("Grace Capital is their lender, not a customer.", [], ["Grace Capital"]),
    ("Will the contract renew in December? Mark it as open.", [], ["Will", "Mark", "December"]),
    ("The Sales Director and the Head of Finance joined late.", [], ["Sales Director", "Head of Finance"]),
    ("Victoria Falls Lodge is one of their accounts.", [], ["Victoria Falls Lodge"]),
    ("Jordan Valley Foods supplies most of their stock.", [], ["Jordan Valley Foods"]),
    ("Their Leeds branch opens in January.", [], ["Leeds", "January"]),
    ("Dalton Mills is evaluating the same tool.", [], ["Dalton Mills"]),
]

if __name__ == "__main__":
    h.main()
