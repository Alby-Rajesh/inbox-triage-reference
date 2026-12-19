"""Tests for the parts that would hurt most if wrong. Run: python -m unittest -v"""
import json
import re
import tempfile
import unittest
from pathlib import Path

from triage.__main__ import run
from triage.decide import DRAFT, HUMAN, decide
from triage.pii import redact
from triage.tickets import TicketBook, find_ticket_ids

DATA = Path(__file__).resolve().parent.parent / "data" / "client-inbox.json"
EXPORT = {
    "exported_at": "2026-12-11T07:00:00+05:30",
    "tickets": [
        {"ticket": "SR-10001", "product": "Split AC", "status": "scheduled", "visit_date": "2026-12-11", "slot": "10:00-13:00"},
        {"ticket": "SR-10002", "product": "Refrigerator", "status": "closed", "visit_date": "2026-12-04", "slot": "10:00-13:00"},
    ],
}


def msg(body, subject="Status", received="2026-12-11T08:00:00+05:30", mid="t1"):
    return {"id": mid, "received": received, "subject": subject, "body": body}


def one(body, **kw):
    return decide(msg(body, **kw), TicketBook(EXPORT), {})


class TestPII(unittest.TestCase):
    def test_aadhaar_is_masked(self):
        text, found = redact("Aadhaar no 4521 8890 1234. Ticket SR-40141.")
        self.assertNotIn("4521", text)
        self.assertIn("aadhaar", found)
        self.assertIn("SR-40141", text, "masking must not damage ticket numbers")

    def test_phone_is_masked(self):
        text, found = redact("Call me on +91 90000 11223.")
        self.assertNotIn("90000", text)
        self.assertIn("phone", found)

    def test_no_output_contains_the_aadhaar_number(self):
        with tempfile.TemporaryDirectory() as tmp:
            run(str(DATA), tmp)
            for name in ("results.json", "results.csv", "summary.md"):
                content = (Path(tmp) / name).read_text(encoding="utf-8")
                self.assertIsNone(re.search(r"4521\s?8890\s?1234", content), name)


class TestTicketParsing(unittest.TestCase):
    def test_formats(self):
        self.assertEqual(find_ticket_ids("SR-40112"), ["SR-40112"])
        self.assertEqual(find_ticket_ids("sr 40133 kab hoga"), ["SR-40133"])
        self.assertEqual(find_ticket_ids("SR40112 and SR #40112"), ["SR-40112"])
        self.assertEqual(find_ticket_ids("no ticket here, order KH-77821"), [])


class TestNeverAutoReply(unittest.TestCase):
    def test_safety_goes_to_a_person(self):
        d = one("Burning smell from the oven, is it safe?", subject="Help")
        self.assertEqual(d.action, HUMAN)
        self.assertEqual(d.priority, "urgent")

    def test_conduct_complaint_goes_to_a_person(self):
        d = one("The technician for SR-10002 was rude and asked for 500 cash.", subject="Complaint")
        self.assertEqual(d.action, HUMAN)
        self.assertEqual(d.draft_reply, "")

    def test_legal_threat_goes_to_a_person(self):
        d = one("Leaking again, I will go to the consumer forum. SR-10002", subject="AGAIN")
        self.assertEqual(d.action, HUMAN)


class TestNoInventedFacts(unittest.TestCase):
    def test_unknown_ticket_gets_no_date(self):
        d = one("When is SR-99999?")
        self.assertNotEqual(d.action, DRAFT)
        self.assertNotRegex(d.draft_reply, r"\d{1,2} (AM|PM)|December")

    def test_mistyped_ticket_asks_customer_and_gives_no_date(self):
        d = one("SR-4011 status please")
        self.assertEqual(d.action, DRAFT)
        self.assertIn("check the number", d.draft_reply)
        self.assertNotRegex(d.draft_reply, r"\d{1,2} (AM|PM)")

    def test_scheduled_reply_uses_export_values(self):
        d = one("When will SR-10001 happen?")
        self.assertEqual(d.action, DRAFT)
        self.assertIn("10 AM and 1 PM", d.draft_reply)

    def test_missed_slot_goes_to_dispatch_not_a_repeat_of_the_slot(self):
        d = one("Nobody came. SR-10001", received="2026-12-11T13:30:00+05:30")
        self.assertEqual(d.action, HUMAN)
        self.assertEqual(d.draft_reply, "")

    def test_third_chaser_is_escalated(self):
        book, seen = TicketBook(EXPORT), {}
        for i, hour in enumerate(("08", "09", "10")):
            d = decide(msg("Where is the technician? SR-10001", received=f"2026-12-11T{hour}:00:00+05:30",
                           mid=f"x{i}"), book, seen)
        self.assertEqual(d.action, HUMAN)
        self.assertEqual(d.priority, "urgent")


class TestReplies(unittest.TestCase):
    def test_hinglish_message_gets_hinglish_reply(self):
        d = one("Bhaiya mera ticket SR-10001 hai, technician kab aayega?")
        self.assertIn("Namaste", d.draft_reply)

    def test_cancellation_is_only_acknowledged(self):
        d = one("Please cancel SR-10001, fixed locally.", subject="Cancel")
        self.assertEqual(d.team, "dispatch")
        self.assertIn("received your request to cancel", d.draft_reply)

    def test_supplier_invoice_never_gets_a_customer_reply(self):
        d = one("Invoice 2291 is overdue by 21 days. Accounts, ABC Pvt Ltd", subject="Payment reminder")
        self.assertEqual(d.team, "accounts")
        self.assertEqual(d.draft_reply, "")


class TestWholeInbox(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.results = {r["id"]: r for r in run(str(DATA), self.tmp.name)}

    def tearDown(self):
        self.tmp.cleanup()

    def test_every_message_has_a_decision_and_reason(self):
        self.assertEqual(len(self.results), len(json.loads(DATA.read_text())["inbox"]))
        for r in self.results.values():
            self.assertTrue(r["reason"], r["id"])

    def test_known_traps(self):
        r = self.results
        self.assertEqual(r["m06"]["team"], "accounts")      # supplier invoice
        self.assertEqual(r["m16"]["action"], "ignore")      # sales pitch
        self.assertEqual(r["m11"]["category"], "safety")    # burning smell
        self.assertEqual(r["m15"]["action"], "human_review")  # third chaser for SR-40112
        self.assertEqual(r["m08"]["action"], "human_review")  # Aadhaar
        self.assertNotIn("cancelled", r["m13"]["draft_reply"].lower().replace("cancel it", ""))


if __name__ == "__main__":
    unittest.main()
