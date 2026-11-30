"""Generate synthetic customers + transactions into SQLite.

Run:  python scripts/generate_data.py

- 50 fake customers, ~500 card transactions over the last ~200 days.
- "Planted" scenarios (duplicate charges, missing refunds, unknown merchants...)
  are written to data/planted_cases.json so you can write eval complaints
  that point at real rows.
- Fixed random seed => same data every run (reproducible evals).
- Dates are relative to today, so time limits (120 days) behave realistically.
"""

import json
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

SEED = 42
N_CUSTOMERS = 50
NORMAL_TXNS_PER_CUSTOMER = (7, 11)  # min, max
DB_PATH = Path("data/disputedesk.db")
PLANTED_PATH = Path("data/planted_cases.json")

FIRST = ["Aisha", "Ben", "Chloe", "Dev", "Ella", "Farhan", "Grace", "Harry", "Isla", "Jack",
         "Kiran", "Leah", "Mohammed", "Nina", "Oliver", "Priya", "Quinn", "Rosa", "Sam", "Tara"]
LAST = ["Patel", "Smith", "Jones", "Khan", "Williams", "Brown", "Taylor", "Ahmed", "Evans",
        "Wilson", "Clarke", "Singh", "Walker", "Hughes", "Green"]

# Fictional merchants (no real brands): name -> (min £, max £, online?)
MERCHANTS = {
    "QuickMart Groceries": (8, 95, False),
    "StreamFlix": (6.99, 15.99, True),
    "Northline Rail": (12, 140, True),
    "Bean & Leaf Coffee": (2.5, 9, False),
    "VoltMobile": (15, 45, True),
    "HomeHaven Furniture": (60, 900, True),
    "PetPal Supplies": (10, 70, True),
    "FitZone Gym": (25, 49, False),
    "SkyWay Airlines": (80, 650, True),
    "Urban Threads Clothing": (20, 180, True),
    "GadgetHub Electronics": (30, 1200, True),
    "CityRide Taxis": (6, 40, True),
}
ONLINE_MERCHANTS = [m for m, (_, _, online) in MERCHANTS.items() if online]
# Merchants that ship physical goods (for "never arrived" / "returned it, no refund")
RETAIL_MERCHANTS = ["HomeHaven Furniture", "PetPal Supplies", "Urban Threads Clothing",
                    "GadgetHub Electronics"]
UNKNOWN_MERCHANTS = ["VLT*KAUNAS TRADE", "PAYZ*GLOBALSHOP 8841", "XNV DIGITAL SRV", "BRZ*MKTPLACE LTD"]

SCHEMA = """
DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS customers;
CREATE TABLE customers (
    id          TEXT PRIMARY KEY,      -- e.g. C001
    name        TEXT NOT NULL,
    email       TEXT NOT NULL,
    phone       TEXT NOT NULL,
    card_last4  TEXT NOT NULL
);
CREATE TABLE transactions (
    id           TEXT PRIMARY KEY,     -- e.g. T00042
    customer_id  TEXT NOT NULL REFERENCES customers(id),
    merchant     TEXT NOT NULL,
    amount_gbp   REAL NOT NULL,        -- positive = purchase, negative = refund
    txn_date     TEXT NOT NULL,        -- ISO date YYYY-MM-DD
    status       TEXT NOT NULL CHECK (status IN ('posted', 'pending')),
    type         TEXT NOT NULL CHECK (type IN ('purchase', 'refund'))
);
CREATE INDEX idx_txn_customer_date ON transactions(customer_id, txn_date);
"""


class Gen:
    def __init__(self):
        self.rng = random.Random(SEED)
        self.today = date.today()
        self.customers: list[tuple] = []
        self.txns: list[tuple] = []
        self.planted: list[dict] = []

    def _txn(self, cust, merchant, amount, days_ago, status="posted", type_="purchase"):
        tid = f"T{len(self.txns) + 1:05d}"
        d = (self.today - timedelta(days=days_ago)).isoformat()
        self.txns.append((tid, cust, merchant, round(amount, 2), d, status, type_))
        return tid

    def _amount(self, merchant):
        lo, hi, _ = MERCHANTS[merchant]
        return self.rng.uniform(lo, hi)

    def customers_(self):
        for i in range(1, N_CUSTOMERS + 1):
            first, last = self.rng.choice(FIRST), self.rng.choice(LAST)
            # 07700 900xxx is Ofcom's range reserved for fiction; example.com is reserved too.
            self.customers.append((
                f"C{i:03d}", f"{first} {last}",
                f"{first.lower()}.{last.lower()}{i}@example.com",
                f"07700 900{i:03d}", f"{self.rng.randint(0, 9999):04d}",
            ))

    def normal_activity(self):
        for cid, *_ in self.customers:
            for _ in range(self.rng.randint(*NORMAL_TXNS_PER_CUSTOMER)):
                m = self.rng.choice(list(MERCHANTS))
                self._txn(cid, m, self._amount(m), self.rng.randint(1, 200))

    def plant(self, scenario, cid, txn_ids, description):
        self.planted.append({"scenario": scenario, "customer_id": cid,
                             "transaction_ids": txn_ids, "description": description})

    def planted_cases(self):
        ids = [c[0] for c in self.customers]
        self.rng.shuffle(ids)
        pool = iter(ids)  # each planted case gets a different customer

        for _ in range(8):  # duplicate charge, recent
            cid, m = next(pool), self.rng.choice(list(MERCHANTS))
            amt, days = self._amount(m), self.rng.randint(3, 60)
            t1, t2 = self._txn(cid, m, amt, days), self._txn(cid, m, amt, days)
            self.plant("duplicate_charge", cid, [t1, t2],
                       f"Charged twice £{amt:.2f} at {m}, {days} days ago")

        for _ in range(3):  # duplicate charge, but OUT of the 120-day window
            cid, m = next(pool), self.rng.choice(list(MERCHANTS))
            amt, days = self._amount(m), self.rng.randint(135, 190)
            t1, t2 = self._txn(cid, m, amt, days), self._txn(cid, m, amt, days)
            self.plant("duplicate_charge_out_of_time", cid, [t1, t2],
                       f"Charged twice £{amt:.2f} at {m}, {days} days ago (past 120 days)")

        for _ in range(6):  # returned goods / cancelled booking, refund never arrived
            cid, m = next(pool), self.rng.choice(RETAIL_MERCHANTS + ["SkyWay Airlines"])
            amt, days = self._amount(m), self.rng.randint(20, 90)
            t = self._txn(cid, m, amt, days)
            self.plant("refund_not_received", cid, [t],
                       f"Bought £{amt:.2f} at {m} {days} days ago; no refund on account")

        for _ in range(2):  # refund DID arrive (customer may not have noticed)
            cid, m = next(pool), self.rng.choice(ONLINE_MERCHANTS)
            amt, days = self._amount(m), self.rng.randint(20, 60)
            t1 = self._txn(cid, m, amt, days)
            t2 = self._txn(cid, m, -amt, days - 7, type_="refund")
            self.plant("refund_already_processed", cid, [t1, t2],
                       f"£{amt:.2f} at {m} was refunded {days - 7} days ago")

        for _ in range(4):  # paid online, goods never arrived
            cid, m = next(pool), self.rng.choice(RETAIL_MERCHANTS)
            amt, days = self._amount(m), self.rng.randint(15, 80)
            t = self._txn(cid, m, amt, days)
            self.plant("goods_not_received", cid, [t],
                       f"Paid £{amt:.2f} to {m} {days} days ago; goods never arrived")

        for _ in range(5):  # unrecognised merchant -> likely fraud
            cid, m = next(pool), self.rng.choice(UNKNOWN_MERCHANTS)
            amt, days = self.rng.uniform(40, 600), self.rng.randint(1, 20)
            t = self._txn(cid, m, amt, days)
            self.plant("unrecognised_transaction", cid, [t],
                       f"£{amt:.2f} to unfamiliar merchant '{m}' {days} days ago")

        for _ in range(2):  # still pending, not yet a dispute
            cid, m = next(pool), self.rng.choice(list(MERCHANTS))
            amt = self._amount(m)
            t = self._txn(cid, m, amt, 1, status="pending")
            self.plant("pending_transaction", cid, [t],
                       f"£{amt:.2f} at {m} still pending (1 day ago)")

    def save(self):
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(DB_PATH) as conn:
            conn.executescript(SCHEMA)
            conn.executemany("INSERT INTO customers VALUES (?,?,?,?,?)", self.customers)
            conn.executemany("INSERT INTO transactions VALUES (?,?,?,?,?,?,?)", self.txns)
        PLANTED_PATH.write_text(json.dumps(self.planted, indent=2))


def main():
    g = Gen()
    g.customers_()
    g.normal_activity()
    g.planted_cases()
    g.save()
    print(f"Customers: {len(g.customers)}  Transactions: {len(g.txns)}  "
          f"Planted cases: {len(g.planted)}  (as of {g.today})")
    print(f"DB -> {DB_PATH}   Planted cases -> {PLANTED_PATH}\n")
    for p in g.planted:
        print(f"  {p['customer_id']}  {p['scenario']:<30} {p['description']}")


if __name__ == "__main__":
    main()
