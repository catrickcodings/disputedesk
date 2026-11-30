"""Load ~200 real, public credit-card complaints from the US CFPB database.

Run:  python scripts/load_cfpb.py                 # fetch from the public CFPB API
      python scripts/load_cfpb.py --csv path.csv  # or use a manually downloaded CSV
                                                  # (consumerfinance.gov/data-research/consumer-complaints)

Why: our 30 eval complaints are written by us. Real complaints are messier (long,
rambling, multiple issues). We use these to stress-test the classifier and redactor.
They are NOT labelled, so they are not part of the scored eval set.

Privacy: the CFPB publishes narratives only with consumer consent and scrubs personal
details (replaced with "XXXX"). Output goes to data/raw/ which is git-ignored.
"""

import argparse
import csv
import json
import random
from pathlib import Path

import httpx

API_URL = "https://www.consumerfinance.gov/data-research/consumer-complaints/search/api/v1/"
OUT_PATH = Path("data/raw/cfpb_credit_card.json")
N = 200
MIN_CHARS, MAX_CHARS = 150, 2500  # skip one-liners and essays


def keep(narrative: str | None) -> bool:
    return bool(narrative) and MIN_CHARS <= len(narrative) <= MAX_CHARS


def from_api(n: int) -> list[dict]:
    params = {
        "product": "Credit card",
        "has_narrative": "true",
        "size": n * 3,  # over-fetch, then filter by length
        "sort": "created_date_desc",
        "no_aggs": "true",
    }
    resp = httpx.get(API_URL, params=params, timeout=60,
                     headers={"User-Agent": "disputedesk-learning-project"})
    resp.raise_for_status()
    data = resp.json()
    # The API returns Elasticsearch-style results: {"hits": {"hits": [{"_source": {...}}]}}
    hits = data["hits"]["hits"] if isinstance(data, dict) else data
    rows = [h.get("_source", h) for h in hits]
    if hits and not any(r.get("complaint_what_happened") for r in rows):
        raise SystemExit(
            "The CFPB API returned complaints but no narrative text (the API currently omits it).\n"
            "Download a CSV instead:\n"
            "  1. Open https://www.consumerfinance.gov/data-research/consumer-complaints/search/\n"
            "  2. Filter: Product = 'Credit card', and tick 'Has narrative'\n"
            "  3. Click 'Export data' -> CSV (filtered results)\n"
            "  4. Run: python scripts/load_cfpb.py --csv ~/Downloads/complaints-XXXX.csv"
        )
    return [
        {
            "complaint_id": str(r.get("complaint_id")),
            "date_received": (r.get("date_received") or "")[:10],
            "issue": r.get("issue"),
            "sub_issue": r.get("sub_issue"),
            "text": r.get("complaint_what_happened"),
        }
        for r in rows
        if keep(r.get("complaint_what_happened"))
    ]


def from_csv(path: Path) -> list[dict]:
    csv.field_size_limit(10_000_000)  # some narratives are very long
    out = []
    with path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r.get("Product", "").lower().startswith("credit card") and keep(
                r.get("Consumer complaint narrative")
            ):
                out.append({
                    "complaint_id": r.get("Complaint ID"),
                    "date_received": r.get("Date received"),
                    "issue": r.get("Issue"),
                    "sub_issue": r.get("Sub-issue"),
                    "text": r.get("Consumer complaint narrative"),
                })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", type=Path, help="Path to a manually downloaded CFPB complaints.csv")
    ap.add_argument("-n", type=int, default=N)
    args = ap.parse_args()

    rows = from_csv(args.csv) if args.csv else from_api(args.n)
    random.Random(42).shuffle(rows)
    rows = rows[: args.n]

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(rows, indent=2, ensure_ascii=False))
    print(f"Saved {len(rows)} complaints -> {OUT_PATH}")

    issues: dict[str, int] = {}
    for r in rows:
        issues[r["issue"]] = issues.get(r["issue"], 0) + 1
    for issue, c in sorted(issues.items(), key=lambda x: -x[1])[:8]:
        print(f"  {c:>3}  {issue}")


if __name__ == "__main__":
    main()
