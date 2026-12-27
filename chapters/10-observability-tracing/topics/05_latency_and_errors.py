"""
FUNDAMENTALS - Latency and errors in a trace

Chapter 9 told you THAT the P95 is bad. The trace of one slow run tells you WHY. Draw the steps on a time line, called a
WATERFALL, and look for:
  * the longest bar WITHOUT children. A parent is only slow because of what is inside it
  * gaps: time in which nothing happens. Often a retry that waits, or a queue
  * a staircase: steps one after another that could run at the same time

SELF TIME = duration of a step minus the time covered by its children. It shows who really uses the time.

Errors: mark the step that failed AND say if the run was saved. A failed step with a good end is a warning, not an error.

You cannot keep every trace forever. SAMPLING means keeping only some:
  * head sampling: decide at the start, for example 10% of all. Cheap, but it loses 90% of the errors
  * tail sampling: decide at the end: keep all errors and slow runs, and a few normal ones. Better, and more work

Read first:
  - OpenTelemetry, traces: https://opentelemetry.io/docs/concepts/signals/traces/
  - OpenTelemetry, sampling: https://opentelemetry.io/docs/concepts/sampling/

Run:  python topics/05_latency_and_errors.py
"""
import random

import _common  # noqa: F401

SPANS = [  # (id, parent, name, start, end, error), seconds
    ("1", None, "shop-agent", 0.0, 9.0, None),
    ("2", "1", "llm: choose tool", 0.0, 1.0, None),
    ("3", "1", "tools", 1.0, 7.5, None),
    ("4", "3", "get_order, try 1", 1.0, 3.0, "timeout"),
    ("5", "3", "get_order, try 2", 5.0, 5.3, None),
    ("6", "3", "get_policy", 5.3, 7.5, None),
    ("7", "1", "llm: answer", 7.5, 9.0, None),
]


def covered(children: list[tuple[float, float]]) -> float:
    """Time in which at least one child is running. Children in parallel are not counted twice."""
    total, until = 0.0, float("-inf")
    for start, end in sorted(children):
        total += max(0.0, end - max(start, until))
        until = max(until, end)
    return total


def waterfall(spans: list[tuple]) -> None:
    for id_, _, name, start, end, error in spans:
        own = end - start - covered([(s[3], s[4]) for s in spans if s[1] == id_])
        bar = " " * round(start * 4) + ("x" if error else "=") * max(1, round((end - start) * 4))
        print(f"{name:18} |{bar:36}| {end - start:4.1f}s  self {own:4.1f}s  {error or ''}")


def sampling(n: int = 10_000) -> None:
    rng = random.Random(1)
    runs = [rng.random() < 0.01 for _ in range(n)]  # True = error
    head = [e for e in runs if rng.random() < 0.10]
    tail = [e for e in runs if e or rng.random() < 0.09]
    print(f"\nerrors that happened: {sum(runs)}")
    for name, kept in (("head 10%", head), ("tail", tail)):
        print(f"{name:9}: {len(kept):5} traces kept, with {sum(kept):3} errors")


if __name__ == "__main__":
    waterfall(SPANS)
    # "tools" has a self time of 2 seconds. No child is running then: it is the waiting time between the two tries.
    sampling()

# BREAK IT: remove the two lines with "get_order, try" from SPANS, like a retry that nobody recorded. The self time of
# "tools" jumps to 4.3 seconds, and you cannot see why. Unexplained self time means: a step is missing in your trace.
