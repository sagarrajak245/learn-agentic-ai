"""
FUNDAMENTALS - "Done" is a claim. And: does every part of the harness help?

1. VERIFY. A model likes to say "done". The harness checks the RESULT with code: tests, a schema, a rule. If something is
wrong, the model gets the problem as a message and goes on. Limit this, or it never ends. For the user, "not verified" is
a better answer than a wrong "done".

2. ABLATE. A harness grows: a rule here, a check there. Each part costs time, tokens and code. Switch the parts off, one
after the other, and run the same evals (chapter 8):
  an eval fails     -> the part has a job, and the eval protects it
  nothing changes   -> a test is missing, or the part is not needed any more
Repeat this with a new model. A better model may not need an old workaround. But do not remove security because the model
"behaves well": those parts are for the bad day.

Read first:
  - Anthropic, building effective agents: https://www.anthropic.com/engineering/building-effective-agents

Run:  python topics/08_verify_and_ablate.py
"""
import json

import _common  # noqa: F401


def check(text: str) -> str | None:
    """None = correct. Otherwise the problem, written so that the model can repair it."""
    try:
        price = json.loads(text)["price"]
    except (ValueError, KeyError, TypeError) as e:
        return f"no valid JSON with a price ({type(e).__name__})"
    return None if type(price) in (int, float) and 0.5 <= price <= 50 else f"price is {price!r}, allowed: 0.5 to 50"


def run(answers: list[str], parts: set[str]) -> str:
    """`answers` is what the scripted model says, one after the other."""
    answers = iter(answers)
    text = next(answers)
    if "strip" in parts:  # an old workaround: some models put ``` around JSON
        text = text.strip("`\n")
    if "verify" in parts:
        for _ in range(2):
            problem = check(text)
            if not problem:
                break
            text = next(answers, text)  # the model gets `problem` as a message and answers again
        if check(text):
            return "not verified"
    return text


CASES = {  # name -> (what the model says, test for the result)
    "correct at once": (['{"price": 2.6}'], lambda r: check(r) is None),
    "second try": (['{"price": 260}', '{"price": 2.6}'], lambda r: check(r) is None),
    "never correct": (["done!", "really done!", "trust me"], lambda r: r == "not verified"),
}

if __name__ == "__main__":
    ALL = {"verify", "strip"}
    for off in (None, "verify", "strip"):
        failed = [name for name, (answers, good) in CASES.items() if not good(run(answers, ALL - {off}))]
        print(f"{'all parts on' if off is None else 'without ' + off:14} -> fails: {failed or 'nothing' + (', so add a test or delete it' if off else '')}")

# BREAK IT: add this case: "with fence": (['```{"price": 2.6}```'], lambda r: check(r) is None). Now "without strip"
# fails, so the part has a job. Then change the 2 in range(2) to 0: no second try any more. Which case notices it?
