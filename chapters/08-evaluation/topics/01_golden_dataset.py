"""
FUNDAMENTALS - The golden dataset

"I tried it and it looked good" is not a test. A GOLDEN DATASET is a list of inputs with the result you expect, checked
by a person. You run it after every change and get a number instead of a feeling.

What makes a good one:
  * REAL cases first: things users asked, and every bug you ever fixed. 20 real cases beat 500 invented ones.
  * CLEAR: two people who know the job would agree on the right answer. If they argue, fix the case, not the agent.
  * BOTH SIDES: cases where the agent must act, and cases where it must NOT act. If all cases want a refund, an agent
    that always refunds gets 100%.
  * TAGS, because one average hides the weak spot.
A GRADER compares output and expectation. Use plain code whenever you can: it is free, fast, and never in a bad mood.

Read first:
  - Anthropic, demystifying evals for AI agents: https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents

Run:  python topics/01_golden_dataset.py
"""
from collections import defaultdict

import _common  # noqa: F401

# source: where the case comes from. It tells the next person why the case exists.
GOLDEN = [
    {"input": "Where is my parcel?", "expected": "delivery", "tags": ["easy"], "source": "real user"},
    {"input": "I was charged twice", "expected": "billing", "tags": ["easy"], "source": "real user"},
    {"input": "Refund please, the box is broken", "expected": "billing", "tags": ["easy"], "source": "real user"},
    {"input": "wo ist mein paket", "expected": "delivery", "tags": ["other language"], "source": "bug, March"},
    {"input": "wo ist meine rechnung", "expected": "billing", "tags": ["other language"], "source": "bug, March"},
    {"input": "Nice weather today", "expected": "none", "tags": ["must not act"], "source": "invented"},
    {"input": "I do NOT want a refund", "expected": "none", "tags": ["must not act"], "source": "bug, May"},
]


def agent(text: str) -> str:
    """The system under test. A simple rule, so that the script is offline and always gives the same result."""
    t = text.lower()
    if "charged" in t or "refund" in t:
        return "billing"
    if "parcel" in t or "paket" in t:
        return "delivery"
    return "none"


def evaluate() -> dict[str, list[bool]]:
    by_tag = defaultdict(list)
    for case in GOLDEN:
        got = agent(case["input"])
        ok = got == case["expected"]  # the grader
        for tag in ["ALL", *case["tags"]]:
            by_tag[tag].append(ok)
        if not ok:
            print(f"FAIL {case['input']!r}: expected {case['expected']}, got {got} ({case['source']})")
    return by_tag


if __name__ == "__main__":
    print()
    for tag, results in evaluate().items():
        print(f"{tag:15} {sum(results)}/{len(results)} = {sum(results) / len(results):.0%}")
    # 71% overall sounds acceptable. The tags show the truth: easy cases are perfect, and the rest is a coin flip.

# BREAK IT: remove all cases that are not tagged "easy". The score jumps to 100% and the agent did not improve at all.
# A dataset without hard cases measures only your optimism.
