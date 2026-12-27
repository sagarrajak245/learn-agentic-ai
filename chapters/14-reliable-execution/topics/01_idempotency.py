"""
FUNDAMENTALS - Idempotency: twice is the same as once

A client pays 40 euros, and the answer gets lost. Was it paid? Nobody knows, so the client asks again. To make this safe,
the client sends an IDEMPOTENCY KEY: one name for one intention. The server remembers the key together with its answer.

Chapter 3 showed the client side: use a stable key. This is the server side, and there are four rules:
  1. same key, same content      -> give the SAVED answer, do nothing
  2. same key, other content     -> error. This is a bug in the client
  3. key and action are saved in ONE transaction. Otherwise a crash between them loses one of the two
  4. two requests at the same moment -> the database decides (primary key), not an `if` in the code

What is a good key? It names the intention: "refund for order A-100". A new random key for each try protects nothing.

Read first:
  - Stripe, idempotent requests: https://docs.stripe.com/api/idempotent_requests
  - AWS, making retries safe: https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/

Run:  python topics/01_idempotency.py
"""
import json
import sqlite3

import _common  # noqa: F401

db = sqlite3.connect(":memory:", isolation_level=None)
db.executescript("""
    CREATE TABLE account (name TEXT PRIMARY KEY, euros INTEGER);
    INSERT INTO account VALUES ('priya', 0);
    CREATE TABLE seen (key TEXT PRIMARY KEY, request TEXT, answer TEXT);
""")


def refund(key: str, user: str, euros: int) -> str:
    request = json.dumps([user, euros])
    db.execute("BEGIN IMMEDIATE")  # nobody else can write until COMMIT
    try:
        old = db.execute("SELECT request, answer FROM seen WHERE key = ?", (key,)).fetchone()
        if old and old[0] != request:
            answer = "ERROR: this key was used for something else"
        elif old:
            answer = old[1] + "  (saved answer)"
        else:
            db.execute("UPDATE account SET euros = euros + ? WHERE name = ?", (euros, user))
            answer = f"paid {euros} euros"
            db.execute("INSERT INTO seen VALUES (?, ?, ?)", (key, request, answer))
        db.execute("COMMIT")  # money and key together, or none of them
        return answer
    except BaseException:
        db.execute("ROLLBACK")
        raise


if __name__ == "__main__":
    print("first try         :", refund("refund-A-100", "priya", 40))
    print("answer lost, again:", refund("refund-A-100", "priya", 40))
    print("same key, 400     :", refund("refund-A-100", "priya", 400))
    print("other order       :", refund("refund-A-101", "priya", 15))
    print("Priya got         :", db.execute("SELECT euros FROM account").fetchone()[0], "euros, correct is 55")

# BREAK IT: use f"refund-{uuid4()}" as the key in the first two calls (from uuid import uuid4). Every call looks
# protected, and the retry pays again. Even the wrong 400 euros are paid now, because nobody knows the old key.
