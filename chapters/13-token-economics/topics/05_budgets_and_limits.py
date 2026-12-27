"""
FUNDAMENTALS - Budgets and limits

An agent decides by itself how many calls it makes. So a mistake can be expensive before anybody wakes up. A budget must
be checked BEFORE the call, by code. After the call, the money is gone.

You do not know the price before the call. So RESERVE the worst case:
  1. worst case = input tokens + the MAXIMUM of output tokens (always set this limit!)
  2. does it still fit? If yes, reserve it. If no, refuse
  3. make the call
  4. replace the reservation by the real cost, and give back the rest

Without a reservation, ten parallel calls all see "there is still money", and all start.

Use several levels, each one stops another kind of accident:
  per task     an agent in a loop               (chapter 7)
  per user     one user, or a stolen account
  per day      everything else, also your own bugs

Plan what happens at the limit: a smaller model, a shorter answer, or an honest "please try tomorrow". A warning at 80%
gives you time.

Read first:
  - OWASP, unbounded consumption: https://genai.owasp.org/llmrisk/llm102025-unbounded-consumption/

Run:  python topics/05_budgets_and_limits.py
"""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Lock

import _common  # noqa: F401

LIMIT = 100  # cents
WORST, REAL = 30, 12  # cents per call


class Naive:
    def __init__(self) -> None:
        self.spent = 0

    def call(self, everybody_is_ready: Barrier) -> bool:
        ok = self.spent + WORST <= LIMIT  # looks at the money ...
        everybody_is_ready.wait()  # ... the call takes some time, and the others look too
        if ok:
            self.spent += REAL
        return ok


class Reserving:
    def __init__(self) -> None:
        self.spent, self.lock = 0, Lock()

    def call(self, everybody_is_ready: Barrier) -> bool:
        with self.lock:  # look and reserve in ONE step
            ok = self.spent + WORST <= LIMIT
            if ok:
                self.spent += WORST
        everybody_is_ready.wait()
        if ok:
            with self.lock:
                self.spent += REAL - WORST  # give back what was not needed
        return ok


def parallel(budget, calls: int) -> int:
    ready = Barrier(calls)
    with ThreadPoolExecutor(calls) as pool:
        return sum(pool.map(lambda _: budget.call(ready), range(calls)))


if __name__ == "__main__":
    for budget in (Naive(), Reserving()):
        done = parallel(budget, 20)
        print(f"{type(budget).__name__:9} limit {LIMIT}, 20 calls at once: {done:2} started, {budget.spent} cents spent")
        done = parallel(budget, 20)
        print(f"{'':9} 20 more                : {done:2} started, {budget.spent} cents spent")

# BREAK IT: forget to give the rest back: remove the line `self.spent += REAL - WORST` (put pass there). The budget is
# "full" after 3 calls, although only 36 cents were used. Users get refused for money that nobody spent.
