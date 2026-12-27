"""
FUNDAMENTALS - Cascade: try the small model first

A router guesses BEFORE the work. A CASCADE looks at the result:
  1. ask the small model
  2. check the answer
  3. only if the check fails, ask the big model

Everything depends on the check. Good ones are code: do the tests pass, is the JSON valid, does the sum fit, is the order
ID real? Asking the small model "are you sure?" is a bad check, because it is sure about its mistakes too.

Costs to remember:
  * a task that goes up pays BOTH models and waits twice
  * wrong answers that the check does not see go out to the customer

So a cascade is good if most tasks are easy AND you have a strong check. Otherwise use a router, or simply the big model.

Read first:
  - FrugalGPT: https://arxiv.org/abs/2305.05176

Run:  python topics/04_cascade.py
"""
import random

from _common import cost

N = 10_000


def cascade(small_right: float, check_finds: float, seed: int = 4) -> tuple[float, int, float]:
    """check_finds: of all WRONG answers, how many does the check notice? Returns money, wrong answers, share going up."""
    rng = random.Random(seed)
    money, wrong, up = 0.0, 0, 0
    for _ in range(N):
        money += cost("small", 6000, 300)
        if rng.random() < small_right:
            continue
        if rng.random() < check_finds:
            up += 1
            money += cost("big", 6000, 300)
            wrong += rng.random() > 0.95  # the big model is right in 95% (invented number)
        else:
            wrong += 1
    return money, wrong, up / N


if __name__ == "__main__":
    print(f"only the big model: ${N * cost('big', 6000, 300):.2f}, about {round(N * 0.05)} wrong\n")
    print("small model right | check finds | money  | wrong | need the big model")
    for small_right, finds in ((0.9, 0.95), (0.9, 0.3), (0.4, 0.95)):
        money, wrong, up = cascade(small_right, finds)
        print(f"{small_right:17.0%} | {finds:11.0%} | ${money:5.2f} | {wrong:5} | {up:.0%}")
    # Line 1 is cheaper AND better than the big model alone. Line 2 has a weak check, and more wrong answers go out.
    # Line 3 has a weak small model: most tasks pay twice, and the cascade costs more than the big model.

# BREAK IT: set check_finds to 0.0 in line 2. No task goes up any more, so you have only the small model with an expensive
# name. The check is the heart of a cascade.
