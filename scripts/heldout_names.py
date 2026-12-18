"""Held-out name sentences. Written before the Step B rule exists.

Do not tune rules on these. Run them at the end, once per design, and record the result.
All names are invented. Run: python scripts/heldout_names.py
"""
import handwritten_names as h

h.CASES = [
    ("Declan Murphy runs procurement for them.", ["Declan", "Murphy"], []),
    ("Joost van den Berg owns the budget on their side.", ["Joost", "Berg"], ["budget"]),
    ("We met Hiroshi at the conference last spring.", ["Hiroshi"], ["spring"]),
    ("Fernanda from the finance team asked about invoicing.", ["Fernanda"], []),
    ("Kwame and I went through the pricing together.", ["Kwame"], []),
    ("Paolo Bianchi, our head of sales, joined late.", ["Paolo", "Bianchi"], ["head of sales"]),
    ("Sunita is the one who approves software spend.", ["Sunita"], []),
    ("Owen Pritchard owns the renewal on their side.", ["Owen", "Pritchard"], ["renewal"]),
    ("Please copy Beatriz on the summary.", ["Beatriz"], []),
    ("Mehmet said the board wants a decision by April.", ["Mehmet"], ["April"]),
    ("Dieter handles all vendor contracts.", ["Dieter"], []),
    ("Tariq Hussain and Imani Brooks are both on the steering group.",
     ["Tariq", "Hussain", "Imani", "Brooks"], []),
    ("Lars will present the numbers on Wednesday.", ["Lars"], ["Wednesday"]),
    ("Joaquin, thanks for the quick turnaround.", ["Joaquin"], []),
    ("Camille Laurent leads the data team.", ["Camille", "Laurent"], ["data team"]),
    ("We are comparing Jordan Systems with CallPilot.", [], ["Jordan Systems", "CallPilot"]),
    ("Our account with Chase is handled separately.", [], ["Chase"]),
    ("The Austin office is closing in June.", [], ["Austin", "June"]),
    ("We are opening offices in Victoria, Georgia and Sydney.", [], ["Victoria", "Georgia", "Sydney"]),
    ("The Paris team and the Dallas team meet in Washington.", [], ["Paris", "Dallas", "Washington"]),
    ("Will the budget cover it? Mark the date for August.", [], ["Will", "Mark", "August"]),
    ("Grant funding does not apply to this project.", [], ["Grant funding"]),
    ("Hunter Logistics is their main carrier.", [], ["Hunter Logistics"]),
    ("The VP of Sales and the Finance Director attended.", [], ["VP of Sales", "Finance Director"]),
    ("Our Head of Customer Support will review it in May.", [], ["Head of Customer Support", "May"]),
]

if __name__ == "__main__":
    h.main()
