"""
CHAPTER 14 PROJECT, part 2 - The world outside: a payment company and an email service (both fake)

They have their own database, like in real life: our transaction cannot include them. Both accept an idempotency key.
Every call is counted, so that the demo can prove what happened.
"""
import sqlite3

from store import DATA

ORDERS = {"A-100": 40, "A-101": 15, "A-102": 120, "A-103": 20}


class Temporary(Exception):
    """Try again later. `after` = seconds that the other side has asked for."""

    def __init__(self, text: str, after: float = 0) -> None:
        super().__init__(text)
        self.after = after


class Permanent(Exception):
    """Another try cannot help."""


def _db() -> sqlite3.Connection:
    db = sqlite3.connect(DATA / "outside.db", timeout=10)
    db.executescript("CREATE TABLE IF NOT EXISTS done (key TEXT PRIMARY KEY, what TEXT);"
                     "CREATE TABLE IF NOT EXISTS calls (key TEXT)")
    return db


def _once(key: str, what: str, fail_first: int = 0) -> str:
    db = _db()
    try:
        with db:
            db.execute("INSERT INTO calls VALUES (?)", (key,))
        if db.execute("SELECT COUNT(*) FROM calls WHERE key = ?", (key,)).fetchone()[0] <= fail_first:
            raise Temporary("503 from the payment company")
        with db:
            db.execute("INSERT OR IGNORE INTO done VALUES (?, ?)", (key, what))
        return db.execute("SELECT what FROM done WHERE key = ?", (key,)).fetchone()[0]
    finally:
        db.close()


def find_order(order: str) -> int:
    if order not in ORDERS:
        raise Permanent(f"order {order} does not exist")
    return ORDERS[order]


def pay(order: str, euros: int) -> str:
    """The key is the ORDER and not the job: two different jobs for the same order pay only once.

    This fits here because we always refund the full price. With part refunds, each approved refund needs its own number.
    """
    return _once(f"refund-{order}", f"{euros} euros paid", fail_first=2 if order == "A-101" else 0)


def send_email(job: int, text: str) -> str:
    return _once(f"email-job-{job}", f"email sent ({len(text)} characters)")


def facts() -> dict[str, tuple[str, int]]:
    """key -> (what was done, number of calls)"""
    db = _db()
    try:
        return {k: (w, db.execute("SELECT COUNT(*) FROM calls WHERE key = ?", (k,)).fetchone()[0])
                for k, w in db.execute("SELECT key, what FROM done ORDER BY key")}
    finally:
        db.close()
