"""
FUNDAMENTALS - Guardrails for quota

Chapter 13 protected your money. This is about another limit: the provider allows only so many tokens per minute, for ALL
your programs together. The typical accident: somebody starts a report over 10,000 old tickets, and the customers in the
chat get errors.

So give the traffic classes:
  chat      a person is waiting     may use everything
  jobs      nobody is waiting       only while less than 50% is used. Otherwise later (queue, chapter 14)
  evals     can run at night        only while less than 25% is used, or with another key and quota

And have a plan for bad times, a switch that you can turn without a deployment (an ops toggle):
  level 0   normal
  level 1   jobs and evals stop
  level 2   small model for simple chats, shorter answers
  level 3   only important requests, honest message for the others

Read the headers of each answer: Groq sends x-ratelimit-remaining-tokens. You see the wall before you hit it.

Read first:
  - Groq, rate limits: https://console.groq.com/docs/rate-limits
  - Feature toggles: https://martinfowler.com/articles/feature-toggles.html

Run:  python topics/07_quota_guardrails.py
"""
import random
from collections import Counter

import _common  # noqa: F401

PER_MINUTE = 8000  # tokens
PART = {"chat": 1.0, "jobs": 0.5, "evals": 0.25}
NO_CLASSES = {"chat": 1.0, "jobs": 1.0, "evals": 1.0}


def hour(part: dict[str, float], seed: int = 15) -> tuple[Counter, Counter]:
    """In each minute: 4 chats, and a report that wants to make 10 calls, and 2 evals. In random order."""
    rng = random.Random(seed)
    served, refused = Counter(), Counter()
    for _ in range(60):
        used = 0
        calls = ["chat"] * 4 + ["jobs"] * 10 + ["evals"] * 2
        rng.shuffle(calls)
        for kind in calls:
            tokens = rng.randint(600, 1400)
            if used + tokens <= PER_MINUTE * part[kind]:
                used += tokens
                served[kind] += 1
            else:
                refused[kind] += 1
    return served, refused


if __name__ == "__main__":
    for name, part in (("all are equal", NO_CLASSES), ("with classes", PART)):
        served, refused = hour(part)
        print(name)
        for kind in PART:
            total = served[kind] + refused[kind]
            print(f"   {kind:6} {served[kind]:3} of {total:3} served, {refused[kind]:3} "
                  f"{'ERRORS for people' if kind == 'chat' else 'later'}")

# BREAK IT: let 12 chats come per minute instead of 4. Even with classes, people get errors now: classes only share the
# quota, they do not make it bigger. Time for level 2, or for a higher limit.
