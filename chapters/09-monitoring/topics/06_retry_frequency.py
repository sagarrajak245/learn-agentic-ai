"""
FUNDAMENTALS - Retry frequency

A retry hides a short problem from the user, which is good. But it also hides it from YOU. The success rate stays at
100%, while the system below gets worse every day. So count retries as their own number:

  retry rate   = extra attempts / calls
  saved by it  = calls that failed first and worked later
  exhausted    = calls that failed on every attempt

A rising retry rate is an early warning: it comes before the first real failures.

Retries also multiply. If the tool, the agent and the job queue each try 3 times, one request can become 27 calls to a
system that is already ill. So retry on ONE level, wait longer each time, add a little randomness (jitter), and limit
the total.

Only repeat what is safe to repeat: reading, or writing with an idempotency key (chapter 2).

Read first:
  - AWS, timeouts, retries and backoff: https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter

Run:  python topics/06_retry_frequency.py
"""
import random

import _common  # noqa: F401

ATTEMPTS = 3


def day(failure_chance: float, calls: int = 1000, seed: int = 5) -> dict[str, int]:
    rng = random.Random(seed)
    count = {"attempts": 0, "saved": 0, "exhausted": 0}
    for _ in range(calls):
        for attempt in range(1, ATTEMPTS + 1):
            count["attempts"] += 1
            if rng.random() >= failure_chance:  # worked
                count["saved"] += attempt > 1
                break
        else:
            count["exhausted"] += 1
    return count


if __name__ == "__main__":
    calls = 1000
    print("day | tool fails | users see success | retry rate | saved by a retry")
    for number, chance in enumerate((0.01, 0.05, 0.10, 0.20, 0.40), 1):
        c = day(chance, calls)
        print(f"{number:3} | {chance:10.0%} | {1 - c['exhausted'] / calls:17.1%} | "
              f"{(c['attempts'] - calls) / calls:10.1%} | {c['saved']:16}")
    print("\none request, 3 levels that try 3 times each:", 3 ** 3, "calls in the worst case")

# BREAK IT: set ATTEMPTS = 10. Users see 100% success even on day 5, and the ill system now gets about 1.7 calls for
# every request. The retry looks like a cure, and it is extra load for the patient.
