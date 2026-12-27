"""
FUNDAMENTALS - PII and redaction

PII = personally identifiable information: name, email, phone, address, card number. Every text that you send to a model
provider leaves your house. So the best protection is: do not send what the task does not need.

If the model must work with the text, use PLACEHOLDERS:
  1. replace: priya@example.com -> <EMAIL_1>
  2. the model works with the placeholder: "I sent the invoice to <EMAIL_1>"
  3. your code puts the real value back, for the right user only
The table with the real values stays with you.

Patterns find things with a fixed form. They do NOT find names, or "the woman in the red house in Main Road". For names
you need a trained tool, and even those miss some. So treat redaction as one layer, not as a guarantee.

False alarms hurt too. Is 1234567890123456 a card or an order number? Real cards pass a checksum (Luhn). Use it.

Do not forget the side doors: logs, traces (chapter 10), memories (chapter 5), error messages, test data.

Read first:
  - Presidio, a tool that finds PII: https://github.com/data-privacy-stack/presidio

Run:  python topics/05_pii_redaction.py
"""
import re

import _common  # noqa: F401


def is_card(number: str) -> bool:
    """Luhn: from the right, double every second digit. The sum must end with 0."""
    digits = [int(c) for c in number if c.isdigit()][::-1]
    total = sum(d if i % 2 == 0 else sum(divmod(d * 2, 10)) for i, d in enumerate(digits))
    return total % 10 == 0


PATTERNS = [
    ("EMAIL", r"[\w.+-]+@[\w-]+\.[\w.-]*\w", lambda s: True),
    ("CARD", r"\b(?:\d[ -]?){15}\d\b", is_card),
    ("PHONE", r"\+\d[\d ]{7,}\d", lambda s: True),
]


def redact(text: str) -> tuple[str, dict[str, str]]:
    table: dict[str, str] = {}
    for kind, pattern, really in PATTERNS:
        def replace(m: re.Match) -> str:
            if not really(m[0]):
                return m[0]
            for placeholder, value in table.items():
                if value == m[0]:
                    return placeholder  # the same value always gets the same placeholder
            placeholder = f"<{kind}_{sum(p.startswith(f'<{kind}_') for p in table) + 1}>"
            table[placeholder] = m[0]
            return placeholder
        text = re.sub(pattern, replace, text)
    return text, table


def restore(text: str, table: dict[str, str]) -> str:
    for placeholder, value in table.items():
        text = text.replace(placeholder, value)
    return text


if __name__ == "__main__":
    message = ("Hi, Priya Sharma here. Write to priya@example.com or call +49 170 1234567. Order 1234567890123456, "
               "card 4111 1111 1111 1111. Again: priya@example.com")
    safe, table = redact(message)
    print("the model sees :", safe)
    reply = "I will write to <EMAIL_1> today."  # the reply of the model
    print("the user sees  :", restore(reply, table))
    print("not found      :", "the name" if "Priya Sharma" in safe else "nothing")

# BREAK IT: replace is_card in PATTERNS with lambda s: True. The order number becomes <CARD_1>, and the agent can no
# longer look up the order. Too much redaction breaks the product, and then somebody switches it off.
