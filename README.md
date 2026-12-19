# Support inbox triage: reference build

Reads a support inbox and the ticket export, sorts each email, and drafts a reply only where the
ticket data supports it. Nothing is sent automatically.

## Run

```bash
python -m triage data/client-inbox.json   # writes out/results.json, out/results.csv, out/summary.md
python -m unittest -v                     # 17 tests
```

Python 3.10+, standard library only. No model API, so no keys.

## How it works

| Step | File | What it does |
|---|---|---|
| 1. Mask personal data | `triage/pii.py` | Aadhaar, phone and email masked before anything else reads the text |
| 2. Find the ticket | `triage/tickets.py` | Matches `SR-40112`, `sr 40133`, `SR40112`; looks it up in the export |
| 3. Sort the email | `triage/classify.py` | Rules in priority order: safety, escalation, supplier, sales, documents, refund, cancellation, new booking, status |
| 4. Decide | `triage/decide.py` | Picks the action (draft, person, forward, ignore), team, priority and reason |
| 5. Draft | `triage/replies.py` | Templates filled only with values from the export, never invented |

Decision rules worth knowing:

- Safety and escalation emails always go to a person, marked urgent.
- A third email about the same ticket in one day goes to a person.
- If the booked slot has already ended, the email goes to dispatch, because the export is probably out of date.
- A valid-looking ticket that isn't in the export goes to dispatch (it may be newer than the export). A mistyped one (wrong length) gets a draft asking the customer to check it. Neither gets a date.
- Cancellations get an acknowledgement only; dispatch cancels first.

## Results on the sample (24 emails)

14 drafts for approval, 6 for a person, 3 forwarded, 1 ignored. Full table in `out/summary.md`.

## Running it on 1,800 emails a week

The rules run in milliseconds and cost nothing. If a model is added as a second opinion for the
emails the rules mark "unknown" (a small share), the cost is a few hundred short calls a week:
pennies with a small model. The real work is connecting to the live ticket and order systems.

## How the team would trust it

1. Week 1-2: every draft is approved by a person. Track how many go out unchanged.
2. Turn on automatic sending only for status replies with high unchanged rates, and only once
   the tool reads live ticket data.
3. Weekly review of anything sent to a person, to add new rules.

## One thing I'd change with more time

Group emails into conversations by sender address, not only by ticket number, so a customer who
writes three times without a ticket number is still recognised as chasing.
