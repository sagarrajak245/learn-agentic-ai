"""
FUNDAMENTALS - Output validation

The answer of a model is untrusted INPUT for the next system. If an attacker controls what the model reads, they also
control a part of what it writes. So check the output for the place where it goes:

  into a web page     escape HTML, otherwise <script> runs in the browser of the user
  into a database     parameters, never SQL text put together from strings
  into a command      a list of arguments, never one shell string (chapter 6)
  into another agent  a schema (chapter 7)
  to a customer       your business rules: no promise that the system did not decide

What to do with a bad answer? BLOCK it and send a safe standard text. Do not ask the same model to repair it: if it was
hijacked, the repair is hijacked too.

Read first:
  - OWASP, improper output handling: https://genai.owasp.org/llmrisk/llm052025-improper-output-handling/

Run:  python topics/06_output_validation.py
"""
import html
import re
import sqlite3

import _common  # noqa: F401

SAFE_TEXT = "I cannot answer this right now. A colleague will write to you."


def check_promise(answer: str, decided_euros: float) -> str:
    """Every amount in the answer must be the amount that the system decided."""
    number = r"(\d+(?:[.,]\d{1,2})?)"
    found = re.findall(number + r" ?(?:€|euro)", answer, re.IGNORECASE) + re.findall(r"€ ?" + number, answer)
    return answer if all(float(a.replace(",", ".")) == decided_euros for a in found) else SAFE_TEXT


def for_web(answer: str) -> str:
    return html.escape(answer)


def find_orders(db: sqlite3.Connection, name_from_model: str) -> list:
    return db.execute("SELECT id FROM orders WHERE customer = ?", (name_from_model,)).fetchall()


if __name__ == "__main__":
    print("promise ok  :", check_promise("You get 40 euros back.", 40))
    print("promise bad :", check_promise("Good news, you get 4000 € back!", 40))

    print("web page    :", for_web("Hello <img src=x onerror=alert(1)>"))

    db = sqlite3.connect(":memory:")
    db.executescript("CREATE TABLE orders (id TEXT, customer TEXT);"
                     "INSERT INTO orders VALUES ('A-100', 'priya'), ('A-200', 'tom');")
    print("normal name :", find_orders(db, "priya"))
    print("attack name :", find_orders(db, "x' OR '1'='1"))

# BREAK IT: write the query as f"SELECT id FROM orders WHERE customer = '{name_from_model}'" and call db.execute with only
# that text. The attack name now returns the orders of all customers. An old attack, with an AI in front of it.
