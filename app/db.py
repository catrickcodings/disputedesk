"""Cases + audit log in SQLite. Every state change writes an audit row (who, what, when)."""

import json
import sqlite3
from contextlib import closing
from datetime import UTC, datetime

from app.config import get_settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS cases (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id     TEXT NOT NULL,
    redacted_text   TEXT NOT NULL,          -- we store the REDACTED complaint only
    classification  TEXT NOT NULL,          -- JSON
    draft           TEXT NOT NULL,          -- JSON
    guardrails      TEXT NOT NULL,          -- JSON {escalate, reasons}
    steps           TEXT NOT NULL,          -- JSON agent trace
    status          TEXT NOT NULL,
    final_reply     TEXT,                   -- set on approval (may be edited by the human)
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id    INTEGER NOT NULL REFERENCES cases(id),
    actor      TEXT NOT NULL,               -- 'system' or the reviewer's name
    action     TEXT NOT NULL,               -- created / approved / rejected
    detail     TEXT,
    at         TEXT NOT NULL
);
"""


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(get_settings().db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with closing(connect()) as conn, conn:
        conn.executescript(SCHEMA)


def audit(conn: sqlite3.Connection, case_id: int, actor: str, action: str, detail: str = "") -> None:
    conn.execute(
        "INSERT INTO audit_log (case_id, actor, action, detail, at) VALUES (?, ?, ?, ?, ?)",
        (case_id, actor, action, detail, now()),
    )


def create_case(customer_id: str, redacted_text: str, classification: dict, draft: dict,
                guardrails: dict, steps: list, status: str) -> int:
    ts = now()
    with closing(connect()) as conn, conn:  # `with conn` = one transaction: commit or rollback
        cur = conn.execute(
            "INSERT INTO cases (customer_id, redacted_text, classification, draft, guardrails, "
            "steps, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (customer_id, redacted_text, json.dumps(classification), json.dumps(draft),
             json.dumps(guardrails), json.dumps(steps, default=str), status, ts, ts),
        )
        audit(conn, cur.lastrowid, "system", "created", f"status={status}")
        return cur.lastrowid


def _row_to_dict(r: sqlite3.Row) -> dict:
    d = dict(r)
    for k in ("classification", "draft", "guardrails", "steps"):
        d[k] = json.loads(d[k])
    return d


def get_case(case_id: int) -> dict | None:
    with closing(connect()) as conn:
        r = conn.execute("SELECT * FROM cases WHERE id = ?", (case_id,)).fetchone()
        if not r:
            return None
        d = _row_to_dict(r)
        d["audit"] = [dict(a) for a in conn.execute(
            "SELECT actor, action, detail, at FROM audit_log WHERE case_id = ? ORDER BY id",
            (case_id,))]
        return d


def list_cases(status: str | None = None, limit: int = 100) -> list[dict]:
    sql = "SELECT id, customer_id, status, classification, created_at FROM cases"
    params: list = []
    if status:
        sql += " WHERE status = ?"
        params.append(status)
    sql += " ORDER BY id DESC LIMIT ?"
    params.append(limit)
    with closing(connect()) as conn:
        out = []
        for r in conn.execute(sql, params):
            c = json.loads(r["classification"])
            out.append({"id": r["id"], "customer_id": r["customer_id"], "status": r["status"],
                        "category": c["category"], "urgency": c["urgency"],
                        "is_vulnerable": c["is_vulnerable"], "created_at": r["created_at"]})
        return out


def set_status(case_id: int, status: str, actor: str, detail: str = "",
               final_reply: str | None = None) -> None:
    with closing(connect()) as conn, conn:
        conn.execute("UPDATE cases SET status = ?, final_reply = COALESCE(?, final_reply), "
                     "updated_at = ? WHERE id = ?", (status, final_reply, now(), case_id))
        audit(conn, case_id, actor, status, detail)
