"""
FUNDAMENTALS - From the incident to the eval

Every bad answer in production is a present: a test case that you did not have. The circle:

  production -> signal (thumbs down, a person repairs it) -> trace -> new golden case -> repair -> gate -> production

The steps:
  1. collect signals, and take the traces behind them. Also some random ones: silent errors give no signal
  2. group them. 30 complaints are often 3 problems
  3. for each group, 1 to 3 cases with the RIGHT answer, written by a person
  4. remove names, addresses and order data. A golden set lives for years, and many people read it
  5. check that the case FAILS with the current release. If it passes, it does not show the problem
  6. repair, and keep the case for ever

A real example for the missing case: in April 2025, OpenAI had to roll back an update of GPT-4o, because the model agreed
with everything. Their report says that the evals looked good, that some testers had a bad feeling, and that there was no
eval for this behaviour. Now there is a place in the process for it.

Read first:
  - OpenAI, what we missed with sycophancy: https://openai.com/index/expanding-on-sycophancy/
  - Anthropic, a postmortem of three issues: https://www.anthropic.com/engineering/a-postmortem-of-three-recent-issues

Run:  python topics/08_from_incident_to_eval.py
"""
import re

import _common  # noqa: F401


def agent(text: str, repaired: bool) -> str:
    """Sorts tickets. The old one does not know German."""
    words = {"refund": "money", "invoice": "money", "late": "delivery"}
    if repaired:
        words |= {"rechnung": "money", "geld": "money", "paket": "delivery"}
    return next((team for word, team in words.items() if word in text.lower()), "other")


# (ticket, team chosen by the agent, team after a person has corrected it)
TRACES = [
    ("Where is my refund? priya@example.com", "money", "money"),
    ("Meine Rechnung ist falsch, Tom Berg, tom@example.com", "other", "money"),
    ("Ich will mein Geld zurück", "other", "money"),
    ("Mein Paket ist nicht da, A-200", "other", "delivery"),
    ("The box is late again", "delivery", "delivery"),
    ("Rechnung fehlt noch", "other", "money"),
]


def clean(text: str) -> str:
    text = re.sub(r"\S+@\S+", "[email]", text)
    return re.sub(r"A-\d+", "[order]", text)


if __name__ == "__main__":
    corrected = [(clean(text), right) for text, chosen, right in TRACES if chosen != right]
    print(f"{len(corrected)} corrected by people")
    new_cases = {}
    for text, right in corrected:
        new_cases.setdefault(right, text)  # one case per group is enough here
    for right, text in new_cases.items():
        print(f"   new case: {text!r} -> {right}")
        print(f"      old agent: {agent(text, False)} (must be wrong), repaired: {agent(text, True)}")
    # Look at the first case: the email is gone, and the NAME is still there. Rules do not find names. A person must look.

# BREAK IT: repair only the word "rechnung" and take only the first case. The gate is green, and the parcels still go to
# the wrong team. One case per GROUP, not one per incident.
