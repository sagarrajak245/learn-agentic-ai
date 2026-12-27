"""
FUNDAMENTALS - Success rate and failure rate

A web server is simple: status 200 or 500. An agent can answer with status 200 and still be wrong. So count OUTCOMES:

  resolved    the job is done, checked by code in the real system (chapter 8)
  escalated   handed to a person. Not a success of the agent, but an honest end
  gave up     step limit, budget or timeout reached
  error       crash, model API down
  unknown     we cannot tell. Report it! A hidden "unknown" quietly becomes a "success"

SLO (service level objective) = the goal you promise yourself, for example "95% of the tasks end as resolved or
escalated". The ERROR BUDGET is the rest: 5% may fail. If it is used up, stop new features and repair.

Always break the number down: by version, by type of task, by customer. One total number hides one broken corner.

Read first:
  - Google SRE book, service level objectives: https://sre.google/sre-book/service-level-objectives/

Run:  python topics/02_success_and_failure_rate.py
"""
from collections import Counter

import _common  # noqa: F401

GOOD_END = {"resolved", "escalated"}
SLO = 0.95

RUNS = (  # (type of task, HTTP status, outcome) times how often it happened
    [("order status", 200, "resolved")] * 900 + [("order status", 200, "gave up")] * 10
    + [("refund", 200, "resolved")] * 20 + [("refund", 200, "escalated")] * 10
    + [("refund", 200, "gave up")] * 40 + [("refund", 500, "error")] * 5 + [("refund", 200, "unknown")] * 15
)


def good_rate(runs: list[tuple]) -> float:
    return sum(outcome in GOOD_END for _, _, outcome in runs) / len(runs)


if __name__ == "__main__":
    print(f"HTTP 200                 : {sum(s == 200 for _, s, _ in RUNS) / len(RUNS):.1%}  <- the server is fine")
    print(f"good end (SLO {SLO:.0%})     : {good_rate(RUNS):.1%}")
    allowed = (1 - SLO) * len(RUNS)
    failed = sum(o not in GOOD_END for _, _, o in RUNS)
    print(f"error budget             : {failed} of {allowed:.0f} allowed failures used\n")
    for task in ("order status", "refund"):
        part = [r for r in RUNS if r[0] == task]
        print(f"{task:12} {good_rate(part):6.1%}  {dict(Counter(o for _, _, o in part))}")

# BREAK IT: change "order status" from 900 to 9000 resolved runs. The total is now far above the goal, and refunds are
# exactly as broken as before. The busy easy task hides the rare important one.
