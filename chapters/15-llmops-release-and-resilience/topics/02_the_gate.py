"""
FUNDAMENTALS - The eval gate in the CI pipeline

CI (continuous integration) runs checks for every change, before it can be merged. For an agent:
  1. seconds   normal tests: tools, parsers, limits. No LLM
  2. minutes   evals: the golden cases of chapter 8 against the new release
  3. the GATE  a rule with an exit code: 0 = go on, 1 = blocked, 2 = could not measure

A good rule has three parts:
  * CRITICAL cases (security, money, health) must always pass
  * nothing that worked before may break without a person saying yes
  * the total must not go down

The difficulty: an LLM is not the same every time. With one run per case, a case that works in 80% of the runs blocks or
passes by luck. People then press "run again" until it is green, and the gate is dead. So:
  * several runs per case, and compare the RATE with the old release
  * critical cases: all runs must pass
  * an API error is "could not measure", never "failed" and never "passed"

For safety: tests from strangers (forks) get no API key. GitHub does this by default for pull requests from forks.

Read first:
  - GitHub, secrets in actions: https://docs.github.com/en/actions/security-for-github-actions/security-guides/using-secrets-in-github-actions

Run:  python topics/02_the_gate.py
"""
import random

import _common  # noqa: F401

# How often is each case right? (Only a simulation knows this.) The new release breaks "invoice", nothing else.
OLD = {"allergy": 1.0, "refund": 0.95, "address": 0.8, "invoice": 0.95, "greeting": 1.0}
NEW = {**OLD, "invoice": 0.3}
CRITICAL = {"allergy"}


def blocked(old: dict, new: dict, runs: int, may_fall: float, rng: random.Random) -> list[str]:
    reasons = []
    for case in old:
        before = sum(rng.random() < old[case] for _ in range(runs)) / runs
        after = sum(rng.random() < new[case] for _ in range(runs)) / runs
        if case in CRITICAL and after < 1:
            reasons.append(f"{case}: critical")
        elif after < before - may_fall:
            reasons.append(f"{case}: {before:.0%} -> {after:.0%}")
    return reasons


def quality_of_gate(runs: int, may_fall: float) -> tuple[float, float]:
    """1000 times: how often is a bad release stopped, and how often a good one (nothing changed)?"""
    rng = random.Random(15)
    stopped = sum(bool(blocked(OLD, NEW, runs, may_fall, rng)) for _ in range(1000)) / 1000
    false_alarm = sum(bool(blocked(OLD, OLD, runs, may_fall, rng)) for _ in range(1000)) / 1000
    return stopped, false_alarm


if __name__ == "__main__":
    print("one decision:", blocked(OLD, NEW, 10, 0.4, random.Random(1)) or "OK")
    print("\nruns per case | bad release stopped | false alarm")
    for runs, may_fall in ((1, 0.0), (5, 0.4), (10, 0.4)):
        stopped, false_alarm = quality_of_gate(runs, may_fall)
        print(f"{runs:13} | {stopped:19.0%} | {false_alarm:.0%}")

# BREAK IT: use 10 runs and may_fall=0.0. Every bad release is stopped, and most good ones too. Nobody will respect this
# gate for long.
