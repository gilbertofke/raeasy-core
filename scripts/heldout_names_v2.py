"""Second held-out name sentences. Written before any particle or cue change.

Do not tune rules on these. Run them once per design and record the summary
lines only. All names are invented. Run: python scripts/heldout_names_v2.py
"""
import handwritten_names as h

h.CASES = [
    ("Wanjiru Kamau leads the finance team at their end.", ["Wanjiru", "Kamau"], ["finance team"]),
    ("Otieno from procurement sent the revised quote.", ["Otieno"], ["procurement"]),
    ("Achieng and I walked through the renewal terms.", ["Achieng"], ["renewal"]),
    ("Please loop in Kipchoge on the budget thread.", ["Kipchoge"], []),
    ("Mwangi said the board will decide in March.", ["Mwangi"], ["March"]),
    ("Njeri handles the vendor contracts on their side.", ["Njeri"], []),
    ("Kiprono Rotich owns the CRM rollout.", ["Kiprono", "Rotich"], ["CRM rollout"]),
    ("Mercy Atieno and Brian Mutua both joined the call.",
     ["Mercy", "Atieno", "Brian", "Mutua"], []),
    ("Aisha de la Cruz signs off on anything over fifty thousand.", ["Aisha", "Cruz"], []),
    ("Pieter van der Merwe runs operations for them.", ["Pieter", "Merwe"], ["operations"]),
    ("Our contact, Ingrid von Stein, prefers email.", ["Ingrid", "Stein"], []),
    ("Layla al-Hassan is the sponsor on their side.", ["Layla", "Hassan"], []),
    ("Thanks, Daniel, that covers it.", ["Daniel"], []),
    ("Have you spoken to Priya about the discount?", ["Priya"], ["discount"]),
    ("Sofia usually approves anything under that threshold.", ["Sofia"], []),
    ("Joyce Wambui, their head of sales, wants a demo.", ["Joyce", "Wambui"], ["head of sales"]),
    ("We are comparing Hunter Media with CallPilot.", [], ["Hunter Media", "CallPilot"]),
    ("Nairobi and Mombasa are the two pilot sites.", [], ["Nairobi", "Mombasa"]),
    ("Grace Capital is their lender, not a customer.", [], ["Grace Capital"]),
    ("Will the contract renew in December? Mark it as open.", [], ["Will", "Mark", "December"]),
    ("The Sales Director and the Head of Finance joined late.", [], ["Sales Director", "Head of Finance"]),
    ("Victoria Falls Lodge is one of their accounts.", [], ["Victoria Falls Lodge"]),
    ("Jordan Valley Foods supplies most of their stock.", [], ["Jordan Valley Foods"]),
    ("Their Kisii branch opens in January.", [], ["Kisii", "January"]),
    ("Dalton Mills is evaluating the same tool.", [], ["Dalton Mills"]),
]

if __name__ == "__main__":
    h.main()
