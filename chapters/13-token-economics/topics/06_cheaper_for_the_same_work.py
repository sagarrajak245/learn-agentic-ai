"""
FUNDAMENTALS - The same work for less

Before you change the model, use the simple switches:

  REASONING EFFORT  gpt-oss has low, medium and high. A classification does not need deep thinking
  OUTPUT            "answer with one word" or a schema. Output costs about twice as much as input here, and more elsewhere
  MAX TOKENS        a limit against runaways. But if it is too small, the answer is cut off, and you pay for nothing
  BATCH             work that can wait until tomorrow costs 50% on Groq. For evals, reports, old data
  NO LLM AT ALL     the cheapest call is the one you do not make. A rule, a database query or a saved answer

Saving an answer for the next user (a RESPONSE CACHE) is strong and dangerous: the same question can have different
answers for different users. So the user or tenant must be a part of the key, if the answer depends on them.

Order of work: first remove calls, then shorten the input, then the output, and then think about the model.

Read first:
  - Groq, reasoning: https://console.groq.com/docs/reasoning
  - Groq, batch: https://console.groq.com/docs/batch

Run:  python topics/06_cheaper_for_the_same_work.py
"""
from _common import cost

N = 100_000  # classifications per month. All token numbers are invented examples

STEPS = [  # (what we change, tokens in, tokens out, share of calls that still happen, price factor)
    ("start", 1500, 400, 1.0, 1.0),
    ("+ effort low", 1500, 120, 1.0, 1.0),
    ("+ answer is one word", 1500, 60, 1.0, 1.0),
    ("+ shorter prompt", 600, 60, 1.0, 1.0),
    ("+ rules for the clear cases", 600, 60, 0.6, 1.0),
    ("+ batch over night", 600, 60, 0.6, 0.5),
]


class Answers:
    """Response cache. shared=True is the dangerous version."""

    def __init__(self, shared: bool) -> None:
        self.shared, self.saved = shared, {}

    def ask(self, user: str, question: str) -> str:
        key = question if self.shared else (user, question)
        return self.saved.setdefault(key, f"the order of {user} arrives Friday")  # the text stands for an LLM call


if __name__ == "__main__":
    first = None
    for name, tokens_in, tokens_out, share, factor in STEPS:
        month = N * share * cost("big", tokens_in, tokens_out) * factor
        first = first or month
        print(f"{name:28} ${month:6.2f}  {month / first:4.0%}")

    for shared in (False, True):
        answers = Answers(shared)
        answers.ask("priya", "Where is my order?")
        print(f"\nshared={shared}: Tom asks, and gets: {answers.ask('tom', 'Where is my order?')}", end="")
    print()

# BREAK IT: change "+ effort low" to 1500 tokens in, 120 out and share 1.3, because the weaker answers must be repeated in
# 30% of the cases. The saving of this step is nearly gone. A cheaper call that must be repeated is not cheaper.
