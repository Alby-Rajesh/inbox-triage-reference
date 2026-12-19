"""Run: python -m triage data/client-inbox.json  (writes out/results.json, out/results.csv, out/summary.md)"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

from .decide import decide
from .tickets import TicketBook


EXPORT_AT = {}


def run(path: str, out_dir: str = "out") -> list[dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    book = TicketBook(data["open_tickets_export"])
    EXPORT_AT["value"] = data["open_tickets_export"]["exported_at"]
    inbox = sorted(data["inbox"], key=lambda m: m["received"])  # thread counting needs time order
    contacts: dict = {}
    results = [decide(m, book, contacts).to_dict() for m in inbox]

    out = Path(out_dir)
    out.mkdir(exist_ok=True)
    (out / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    with open(out / "results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        w.writeheader()
        for r in results:
            w.writerow({**r, "pii_removed": ",".join(r["pii_removed"])})
    (out / "summary.md").write_text(summary(results), encoding="utf-8")
    return results


def summary(results: list[dict]) -> str:
    actions = Counter(r["action"] for r in results)
    lines = ["# Inbox triage: 11 December 2026", "",
             f"{len(results)} emails. " + ", ".join(f"{v} {k}" for k, v in actions.most_common()), "",
             f"Ticket data comes from the export taken at {EXPORT_AT.get('value', 'unknown')}. "
             "Nothing is sent automatically: every draft needs a person to approve it.", "",
             "Sorted by priority, so the team works top to bottom.", "",
             "| id | category | action | team | priority | ticket | reason |", "|---|---|---|---|---|---|---|"]
    order = {"urgent": 0, "high": 1, "normal": 2, "low": 3}
    for r in sorted(results, key=lambda r: (order[r["priority"]], r["received"])):
        lines.append(f"| {r['id']} | {r['category']} | {r['action']} | {r['team']} | {r['priority']} | "
                     f"{r['ticket'] or '-'} | {r['reason']} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "data/client-inbox.json"
    res = run(src)
    print(summary(res))
