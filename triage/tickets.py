"""Find ticket numbers in free text and look them up in the field-service export."""
import re
from datetime import datetime

# Matches SR-40112, sr 40133, SR40112, SR #40112. Captures the digits only.
TICKET_RE = re.compile(r"\bsr[\s#-]*(\d{3,6})\b", re.IGNORECASE)
VALID_DIGITS = 5  # every real ticket in the export has 5 digits


def find_ticket_ids(text: str) -> list[str]:
    """Return ticket ids in the canonical 'SR-12345' form, in order, without duplicates."""
    seen = []
    for digits in TICKET_RE.findall(text):
        tid = f"SR-{digits}"
        if tid not in seen:
            seen.append(tid)
    return seen


def looks_malformed(ticket_id: str) -> bool:
    return len(ticket_id.split("-")[1]) != VALID_DIGITS


class TicketBook:
    def __init__(self, export: dict):
        self.exported_at = datetime.fromisoformat(export["exported_at"])
        self.by_id = {t["ticket"]: t for t in export["tickets"]}

    def get(self, ticket_id: str):
        return self.by_id.get(ticket_id)

    @staticmethod
    def slot_end(ticket: dict, tz) -> datetime | None:
        """End of the booked slot, e.g. visit 2026-12-11 slot 10:00-13:00 -> 2026-12-11 13:00."""
        if not ticket.get("visit_date") or not ticket.get("slot"):
            return None
        end = ticket["slot"].split("-")[1]
        return datetime.fromisoformat(f"{ticket['visit_date']}T{end}:00").replace(tzinfo=tz)

    @staticmethod
    def slot_start(ticket: dict, tz) -> datetime | None:
        if not ticket.get("visit_date") or not ticket.get("slot"):
            return None
        start = ticket["slot"].split("-")[0]
        return datetime.fromisoformat(f"{ticket['visit_date']}T{start}:00").replace(tzinfo=tz)
