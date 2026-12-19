"""Turn one email into a decision: what kind it is, what should happen, and a draft reply if one is safe."""
from dataclasses import dataclass, field, asdict
from datetime import datetime

from . import replies
from .classify import classify, language
from .pii import redact
from .tickets import TicketBook, find_ticket_ids, looks_malformed

# Actions. Nothing is ever sent automatically in this first version.
DRAFT = "draft_for_approval"   # safe reply drafted from ticket data; a person approves before sending
HUMAN = "human_review"         # a person must read and reply
FORWARD = "forward"            # belongs to another team
IGNORE = "ignore"              # no reply needed

REPEAT_CONTACT_LIMIT = 3  # third email about the same ticket in a day goes to a person


@dataclass
class Decision:
    id: str
    received: str
    subject: str
    category: str
    action: str
    team: str
    priority: str
    ticket: str | None
    ticket_status: str | None
    reason: str
    pii_removed: list = field(default_factory=list)
    draft_reply: str = ""

    def to_dict(self):
        return asdict(self)


def decide(msg: dict, book: TicketBook, contacts_so_far: dict) -> Decision:
    received = datetime.fromisoformat(msg["received"])
    subject, _ = redact(msg["subject"])
    body, pii = redact(msg["body"])
    ids = find_ticket_ids(f"{subject} {body}")
    tid = ids[0] if ids else None
    category, reason = classify(subject, body, has_ticket=bool(ids))
    lang = language(body)

    # Count how many times this customer has written about the same ticket today.
    if tid:
        contacts_so_far[tid] = contacts_so_far.get(tid, 0) + 1
    contacts = contacts_so_far.get(tid, 0) if tid else 0

    ticket = book.get(tid) if tid else None
    d = Decision(id=msg["id"], received=msg["received"], subject=subject, category=category, action=HUMAN,
                 team="support", priority="normal", ticket=tid,
                 ticket_status=ticket["status"] if ticket else None, reason=reason, pii_removed=pii)

    if category == "safety":
        d.priority, d.team = "urgent", "support_lead"
        d.reason += "; a person must call the customer"
        d.draft_reply = replies.safety_holding()  # holding reply only; still needs approval
        return d

    if category == "escalation":
        d.priority, d.team = "urgent", "support_lead"
        if ticket and ticket["status"] == "closed" and "repeat failure" in reason:
            d.reason += f"; ticket {tid} is marked closed but the customer says it is not resolved"
        return d

    if category == "supplier":
        d.action, d.team, d.reason = FORWARD, "accounts", reason + "; forward to accounts, no customer reply"
        return d

    if category == "sales":
        d.action, d.team, d.priority = IGNORE, "none", "low"
        return d

    if category == "documents":
        d.team = "warranty_claims"
        if "aadhaar" in pii:
            d.reason += "; contained an Aadhaar number, masked here. Do not quote it back or forward the original"
        return d

    if category == "refund":
        d.team = "refunds"
        d.action = FORWARD
        d.reason += "; order data (KH- numbers) is not in the ticket export"
        return d

    if category == "cancellation":
        d.team = "dispatch"
        if ticket:
            d.action = DRAFT
            d.reason += "; dispatch must cancel it first. The draft only acknowledges the request"
            d.draft_reply = replies.cancellation_received(tid)
        return d

    if category == "new_booking":
        d.action, d.team = DRAFT, "dispatch"
        d.draft_reply = replies.new_booking()
        return d

    if category == "unknown" or not tid:
        return d

    # From here on: a status question with a ticket number.
    if contacts >= REPEAT_CONTACT_LIMIT:
        d.priority, d.team = "urgent", "support_lead"
        d.reason = f"customer has written {contacts} times today about {tid}; call them"
        return d

    if not ticket:
        if looks_malformed(tid):
            d.action = DRAFT
            d.reason = f"ticket {tid} looks mistyped; draft asks the customer to confirm, and gives no date"
            d.draft_reply = replies.ticket_not_found(tid, lang)
        else:
            d.team = "dispatch"
            d.reason = (f"{tid} is a valid number but not in the export; it may have been booked after the export "
                        f"was taken. Check the live system before replying")
        return d

    status, product = ticket["status"], ticket["product"]
    if contacts == 2:
        d.priority = "high"

    if status == "scheduled":
        end = book.slot_end(ticket, received.tzinfo)
        if end and received >= end:
            d.priority, d.team = "urgent", "dispatch"
            d.reason = f"booked slot for {tid} has already ended; the export may be out of date. Check with the technician"
            return d
        start = book.slot_start(ticket, received.tzinfo)
        visit = datetime.fromisoformat(ticket["visit_date"]).date()
        d.action = DRAFT
        d.reason = f"{tid} is scheduled; reply built from the ticket export"
        if start and received >= start:
            d.priority = "high"
            d.reason += "; the slot has started, so dispatch should confirm the technician is on the way"
        d.draft_reply = replies.scheduled(tid, product, visit, ticket["slot"], received.date(), lang,
                                          follow_up=contacts >= 2)
        return d

    if status == "unassigned":
        d.action, d.team = DRAFT, "dispatch"
        d.reason = f"{tid} has no technician yet; dispatch should assign one"
        d.draft_reply = replies.unassigned(tid, product, lang)
        return d

    if status == "awaiting_part":
        d.action = DRAFT
        d.reason = f"{tid} is waiting for a spare part"
        d.draft_reply = replies.awaiting_part(tid, product, lang)
        return d

    if status == "closed":
        d.reason = f"{tid} is closed but the customer is still asking about it"
        return d

    d.reason = f"{tid} has status '{status}', which has no reply template yet"
    return d
