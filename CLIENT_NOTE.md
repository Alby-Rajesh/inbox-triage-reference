# Note to Kelvin Home Appliances: your support inbox

**To:** Head of Customer Operations
**Re:** AI replies for the support inbox

Thank you for sending Thursday's inbox and the ticket export. I've built a first version and run it on all 24 emails. Below is what it does, what I recommend for Monday, and three points I'd push back on.

## What I built

A tool that reads each email and decides what should happen to it:

- **Status questions** (about half your inbox: "when is my technician coming?") get a reply drafted from your ticket data: the date and time slot, or "waiting for a part", or "a technician is being assigned". Replies to Hindi messages are drafted in Hinglish.
- **Everything that needs a person** goes to the right queue, with the reason: safety issues, complaints, refunds, cancellations, supplier invoices and identity documents.
- **Personal data** (Aadhaar and phone numbers) is masked before anything else reads the email.

On Thursday's 24 emails: 14 drafts ready for approval, 6 for a person to handle, 3 forwarded to another team (refunds, accounts), 1 sales email ignored.

## What I recommend for Monday

Go live with **drafts, not automatic sending**. Your team approves each reply with one click. Most status drafts should go out unchanged, so this still saves most of the typing. Once we see how often the team edits them, we can turn on automatic sending for plain status replies only.

## Where I'd push back

1. **Not every email should get an automatic reply.** Thursday's inbox had a microwave giving off a burning smell, a customer threatening the consumer forum after three visits, and a report of a technician asking for ₹500 in cash. An automatic reply to any of these could do real harm. These need a person today.
2. **We shouldn't send everything to an AI model.** One customer sent their Aadhaar number, and the inbox also holds supplier invoices. I mask personal data first, and most emails don't need a model at all: simple rules sort them reliably and cost nothing.
3. **The ticket data must be live.** Your export was taken at 7 AM. By noon, the SR-40112 customer had written three times saying nobody came, while the export still said the visit was on schedule. A reply quoting that slot would have made things worse. Before any reply goes out on its own, it should read the ticket system directly.

## Next steps

1. Connect to your ticket system so replies use the current status.
2. Connect to your order system so refund questions (KH- numbers) can be answered.
3. Have dispatch confirm cancellations in the system before we tell the customer.
4. Run with your team approving replies for two weeks and track how often they change a draft.

Happy to walk your team through it.
