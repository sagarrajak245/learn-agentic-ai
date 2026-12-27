"""
FUNDAMENTALS - Retries with backoff and jitter

Many errors are gone after a second. So try again, but politely:
  BACKOFF   wait longer after each error: 1, 2, 4, 8 seconds, with a maximum
  JITTER    a random part of this time. Without it, all clients that failed together come back together
  LIMIT     a maximum number of tries, and a deadline for the user who waits

What to retry:
  yes    429 (use the `retry-after` header if there is one), 500, 503, lost connection
  no     400, 401, 404. The answer will be the same tomorrow
  only with an idempotency key: everything that changes something, after a timeout

Retry in ONE layer only. If five layers try three times each, one click becomes 3 x 3 x 3 x 3 x 3 = 243 calls. And SDKs
retry silently too (Groq and OpenAI: 2 times by default)!

Read first:
  - AWS, timeouts, retries and backoff: https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/
  - Groq, rate limits: https://console.groq.com/docs/rate-limits

Run:  python topics/02_retries_with_backoff.py
"""
import random
from collections import Counter

import _common  # noqa: F401


def wait_time(attempt: int, jitter: bool, rng: random.Random, retry_after: float | None = None) -> float:
    longest = min(30, 2 ** attempt)  # 1, 2, 4, 8, 16, 30, 30
    wait = rng.uniform(0, longest) if jitter else longest
    return wait + (retry_after or 0)  # never earlier than the server asks, and still not all at the same moment


def crowd(jitter: bool, clients: int = 200, capacity: int = 40) -> tuple[int, int, int]:
    """All clients fail at second 0. The server can do 40 calls per second. Returns busiest second, calls, end."""
    rng = random.Random(14)
    plan = Counter()
    waiting = [(round(wait_time(0, jitter, rng)), 1) for _ in range(clients)]  # (second, attempt)
    calls = 0
    while waiting:
        waiting.sort()
        second, attempt = waiting.pop(0)
        plan[second] += 1
        calls += 1
        if plan[second] > capacity:  # too many in this second: refused, try later
            waiting.append((second + max(1, round(wait_time(attempt, jitter, rng))), attempt + 1))
    return max(plan.values()), calls, max(plan)


if __name__ == "__main__":
    rng = random.Random(1)
    print("no jitter  :", [wait_time(i, False, rng) for i in range(7)])
    print("with jitter:", [round(wait_time(i, True, rng), 1) for i in range(7)])
    print("server says 20 seconds:", round(wait_time(0, True, rng, retry_after=20), 1))
    print("\n200 clients, 40 calls per second possible")
    for jitter in (False, True):
        top, calls, end = crowd(jitter)
        print(f"   jitter {jitter!s:5}: {calls} calls, {top} in the worst second, all served after {end} seconds")

# BREAK IT: let wait_time always return 1, the famous `sleep(1)` in a loop. 600 calls instead of 407, so every third call
# is wasted. It is still quick here, but only because saying no costs nothing in this simulation. A real server that is
# overloaded gets slower with every call, also with the refused ones.
