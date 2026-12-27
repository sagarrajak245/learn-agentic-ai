"""
FUNDAMENTALS - Task completion, and doing it again and again

TASK COMPLETION: did the goal happen in the WORLD? Look at the final state (database, files), not at the agent's words.
"Your refund is on the way" is not a refund.

RELIABILITY: agents are random, so one run proves little. Run each task several times and choose the right number:
  pass@k  at least ONE of k tries works   -> good if a person picks the best result (coding, drafts)
  pass^k  ALL k tries work                -> good if every customer needs a correct result (support, payments)
An agent with 90% per run sounds great. All of 8 customers get a correct result only with 0.9^8 = 43% chance.

Every trial must start fresh. If run 2 sees the refund of run 1, you measure leftovers.

Read first:
  - tau-bench (final database state, pass^k): https://arxiv.org/abs/2406.12045
  - Anthropic, demystifying evals: https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents

Run:  python topics/06_task_completion_and_reliability.py
"""
import random
from math import comb

import _common  # noqa: F401


def agent(database: dict, rng: random.Random) -> str:
    """Refunds order A-1. In about 1 of 4 runs it forgets the tool call, but it always SAYS that it worked."""
    if rng.random() > 0.25:
        database["A-1"] = "refunded"
    return "Your refund is on the way!"


def run_trials(n: int, seed: int = 3) -> tuple[int, int]:
    rng = random.Random(seed)  # fixed seed: the lesson always shows the same numbers
    said, happened = 0, 0
    for _ in range(n):
        database = {"A-1": "paid"}  # fresh for every trial
        answer = agent(database, rng)
        said += "refund is on the way" in answer
        happened += database["A-1"] == "refunded"
    return said, happened


def pass_at_k(successes: int, n: int, k: int) -> float:
    """Chance that at least one of k runs works, estimated from n runs."""
    return 1 - comb(n - successes, k) / comb(n, k)


def pass_hat_k(successes: int, n: int, k: int) -> float:
    """Chance that all k runs work, estimated from n runs."""
    return comb(successes, k) / comb(n, k)


if __name__ == "__main__":
    n = 40
    said, happened = run_trials(n)
    print(f"graded by the answer        : {said}/{n}")
    print(f"graded by the database      : {happened}/{n}\n")
    print(" k | pass@k (one works) | pass^k (all work)")
    for k in (1, 3, 8):
        print(f"{k:2} | {pass_at_k(happened, n, k):18.0%} | {pass_hat_k(happened, n, k):17.0%}")

# BREAK IT: move database = {"A-1": "paid"} above the for loop. After the first success the order stays "refunded", so
# nearly all later runs count as passed. Shared state between trials makes a bad agent look good.
