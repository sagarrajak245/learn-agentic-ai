"""
FUNDAMENTALS - Canary: first a few users

Evals only know the cases that you thought of. Real users always find others. So give a new release to a small part of the
users first, the CANARY, and compare it with the rest, the CONTROL group, at the same time.

  1% or 5% -> look -> 25% -> look -> 100%         and at any problem: back to 0%

Four rules:
  * the same user always gets the same release. Use a hash of the user ID, not a random number per request
  * compare at the SAME time. "Better than last week" can also mean that there was a holiday last week
  * wait for enough data. 1 error in 10 answers says nothing
  * decide BEFORE the start which number stops it: errors, handovers to people, cost, time

What to measure if nobody tells you what is right? Signals: the user asks again, a person must repair it, thumbs down, a
tool fails. They are not perfect, but both groups have the same problem, so you can compare.

Read first:
  - Google SRE, canarying releases: https://sre.google/workbook/canarying-releases/

Run:  python topics/03_canary.py
"""
import hashlib
import random
from math import sqrt

import _common  # noqa: F401


def in_canary(user: str, release: str, percent: int) -> bool:
    """The release is part of the hash, so that not always the same users are the first ones."""
    return int(hashlib.sha256(f"{release}:{user}".encode()).hexdigest(), 16) % 100 < percent


def decide(bad_new: int, all_new: int, bad_old: int, all_old: int, least: int = 200) -> str:
    if min(all_new, all_old) < least:
        return "wait, not enough data"
    new, old = bad_new / all_new, bad_old / all_old
    both = (bad_new + bad_old) / (all_new + all_old)
    luck = sqrt(both * (1 - both) * (1 / all_new + 1 / all_old))  # how much difference is normal by luck
    return "STOP" if new - old > 2 * luck else "no problem seen"


def day(bad_rate_new: float, requests: int, percent: int = 10, seed: int = 15) -> str:
    rng = random.Random(seed)
    count = {True: [0, 0], False: [0, 0]}  # canary? -> [bad, all]
    for _ in range(requests):
        canary = in_canary(f"user-{rng.randrange(5000)}", "r2", percent)
        count[canary][0] += rng.random() < (bad_rate_new if canary else 0.05)
        count[canary][1] += 1
    (bad_new, all_new), (bad_old, all_old) = count[True], count[False]
    return (f"canary {bad_new:3}/{all_new:<5} control {bad_old:4}/{all_old:<6} -> "
            f"{decide(bad_new, all_new, bad_old, all_old)}")


if __name__ == "__main__":
    print("Priya, 3 requests:", [in_canary("priya", "r2", 10) for _ in range(3)], "always the same")
    print("share of 10,000 users:", sum(in_canary(f"u{i}", "r2", 10) for i in range(10_000)) / 10_000)
    print("\nold release: 5% bad answers")
    for bad_rate, requests in ((0.12, 500), (0.12, 5000), (0.05, 5000), (0.055, 5000)):
        print(f"   new has {bad_rate:5.1%} bad, {requests:5} requests: {day(bad_rate, requests)}")
    # Last line: the new one really is a little worse, and the canary cannot see it. Small differences need MANY requests.

# BREAK IT: use least=5. Run day(0.05, 150, seed=...) with 20 different seeds, and count how often a good release is
# stopped, only because of bad luck.
