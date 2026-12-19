"""Rule-based sorting of an email into one category.

Rules are checked in priority order: anything that could hurt someone, or the business,
wins over a routine status question. Rules are deliberate here: every decision has a
readable reason, and they cost nothing to run on 1,800 emails a week.
"""
import re

# (category, reason, keyword patterns). First match wins, so order matters.
RULES = [
    ("safety", "possible fire or electrical hazard",
     [r"burn", r"smoke", r"spark", r"fire", r"shock", r"melt", r"\bis it safe\b"]),
    ("escalation", "complaint about technician conduct or payment",
     [r"\brude\b", r"\bcash\b", r"extra .*(money|cash|₹|rs)", r"bribe", r"misbehav"]),
    ("escalation", "repeat failure or legal threat",
     [r"consumer (forum|court)", r"\blegal\b", r"lawyer", r"third visit", r"\bagain\b.*\b(leak|broke|fail)",
      r"(leak|broke|fail)\w*\s+again"]),
    ("supplier", "supplier or vendor mail, not a customer",
     [r"\binvoice \d+", r"overdue", r"payment reminder", r"pvt\.? ltd", r"\bspares\b"]),
    ("sales", "unsolicited sales pitch",
     [r"partnership", r"\b\d+\+? brands\b", r"15 minutes", r"book a demo", r"cut your .* volume"]),
    ("documents", "customer sending identity or claim documents",
     [r"aadhaar", r"\bpan card\b", r"documents?\b", r"attaching"]),
    ("refund", "refund or return question",
     [r"refund", r"money back", r"\breturned\b", r"\bKH-\d+"]),
    ("cancellation", "request to cancel a booking",
     [r"\bcancel"]),
    ("new_booking", "new installation or service booking",
     [r"\binstall", r"how do i (book|register)", r"\bbook (a|an|my)\b"]),
    ("status", "asking when the technician will come",
     [r"status", r"\bwhen\b", r"\bkab\b", r"technician", r"scheduled", r"confirm", r"any update",
      r"nobody", r"following up", r"visit"]),
]

HINGLISH = re.compile(r"\b(kab|hai|hain|batao|aayega|bhaiya|kal|mera|kar rahe|hoga|please batao)\b", re.I)


def classify(subject: str, body: str, has_ticket: bool) -> tuple[str, str]:
    text = f"{subject}\n{body}"
    for category, reason, patterns in RULES:
        if any(re.search(p, text, re.IGNORECASE) for p in patterns):
            return category, reason
    if has_ticket:
        return "status", "mentions a ticket number with no other request"
    return "unknown", "no rule matched; a person should read it"


def language(text: str) -> str:
    return "hinglish" if len(HINGLISH.findall(text)) >= 2 else "english"
