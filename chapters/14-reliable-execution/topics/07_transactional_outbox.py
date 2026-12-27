"""
FUNDAMENTALS - Transactional outbox

"Save the refund in the database AND send a message to the email service." These are two systems, and no transaction
covers both. A crash between them gives you
  first save, then send    a refund that nobody hears about
  first send, then save    an email about a refund that does not exist

The OUTBOX solves it: write the message into a table of the SAME database, in the same transaction. Both are saved, or
none. A second small program (the RELAY) reads the table and sends the messages.

The relay can crash too, after sending and before noting it. Then the message goes out twice. So the receiver needs the
message ID to recognize it: at least once + idempotency, as always in this chapter.

When you do not need it: if the queue is a table in the same database, one transaction is enough.

Read first:
  - Transactional outbox: https://microservices.io/patterns/data/transactional-outbox.html

Run:  python topics/07_transactional_outbox.py
"""
import sqlite3

import _common  # noqa: F401


class Crash(Exception):
    pass


class EmailService:
    def __init__(self) -> None:
        self.seen, self.sent = set(), []

    def receive(self, message_id: str, text: str) -> None:
        if message_id not in self.seen:  # it can come twice
            self.seen.add(message_id)
            self.sent.append(text)


def new_db() -> sqlite3.Connection:
    db = sqlite3.connect(":memory:")
    db.executescript("CREATE TABLE refund (order_id TEXT);"
                     "CREATE TABLE outbox (id INTEGER PRIMARY KEY, text TEXT, sent INTEGER DEFAULT 0)")
    return db


def direct(db, email: EmailService, order: str, crash: bool) -> None:
    with db:  # a transaction: COMMIT at the end, ROLLBACK after an exception
        db.execute("INSERT INTO refund VALUES (?)", (order,))
    if crash:
        raise Crash
    email.receive(order, f"refund for {order}")


def with_outbox(db, order: str, crash: bool) -> None:
    with db:
        db.execute("INSERT INTO refund VALUES (?)", (order,))
        db.execute("INSERT INTO outbox (text) VALUES (?)", (f"refund for {order}",))
    if crash:
        raise Crash


def relay(db, email: EmailService, crash_after_send: bool = False) -> None:
    for number, text in db.execute("SELECT id, text FROM outbox WHERE sent = 0 ORDER BY id").fetchall():
        email.receive(f"message-{number}", text)
        if crash_after_send:
            raise Crash
        with db:
            db.execute("UPDATE outbox SET sent = 1 WHERE id = ?", (number,))


def show(name: str, db, email: EmailService) -> None:
    refunds = [r[0] for r in db.execute("SELECT order_id FROM refund")]
    print(f"{name:12} refunds {refunds}, emails {email.sent}")


if __name__ == "__main__":
    db, email = new_db(), EmailService()
    try:
        direct(db, email, "A-100", crash=True)
    except Crash:
        pass
    show("direct", db, email)

    db, email = new_db(), EmailService()
    try:
        with_outbox(db, "A-100", crash=True)
    except Crash:
        pass
    try:
        relay(db, email, crash_after_send=True)  # the relay has bad luck too
    except Crash:
        pass
    relay(db, email)  # started again
    show("with outbox", db, email)

# BREAK IT: remove the line `if message_id not in self.seen:` (and move its two lines to the left). Priya gets two emails.
