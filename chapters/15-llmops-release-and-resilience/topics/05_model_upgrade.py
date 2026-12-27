"""
FUNDAMENTALS - A new model, because you want it or because you must

Models are switched off. Groq, for example, has stopped several models in 2026 and names a replacement for most of them.
After the date, every request is an error. So:
  * keep a list: which model do we use where, and until when does it live?
  * let a program check it every week, not a person
  * plan the change early. It is a project, not a change of one line

A new model is not simply "better". It can be better in general and worse in YOUR cases. Typical differences: other tool
calls, longer answers, another price, other reactions to the same prompt.

The way:
  1. run your evals with the same prompt, old and new model side by side
  2. look at the cases that CHANGED, not only at the total
  3. repair the prompt for the new model
  4. SHADOW: the new model gets real requests too, but its answers are only saved and compared. Its tools must not do
     anything!
  5. canary (topic 03)

Read first:
  - Groq, deprecations: https://console.groq.com/docs/deprecations

Run:  python topics/05_model_upgrade.py
"""
from datetime import date

import _common  # noqa: F401

USED = {"answer": "model-large-2", "classify": "model-mini-1", "judge": "model-large-1"}
END = {"model-mini-1": (date(2027, 1, 20), "model-mini-2"), "model-large-1": (date(2026, 12, 1), "model-large-2")}


def check_models(today: date) -> list[str]:
    lines = []
    for job, model in USED.items():
        if model not in END:
            lines.append(f"ok      {job}: {model}")
            continue
        end, better = END[model]
        days = (end - today).days
        state = "BROKEN" if days <= 0 else "SOON" if days < 60 else "plan"
        lines.append(f"{state:7} {job}: {model} ends {end}, use {better}")
    return lines


# case -> (right with the old model, right with the new model). Invented results
CASES = {
    "refund rule": (True, True), "allergy": (True, False), "two orders": (False, True), "angry customer": (False, True),
    "wrong ID": (True, True), "address": (False, True), "small talk": (True, True), "invoice": (True, True),
}

if __name__ == "__main__":
    print(*check_models(date(2026, 12, 28)), sep="\n")
    old, new = (sum(case[i] for case in CASES.values()) for i in (0, 1))
    print(f"\nold model {old}/8, new model {new}/8. Better! But look at the changes:")
    for name, (before, after) in CASES.items():
        if before != after:
            print(f"   {name:15} {'fixed' if after else 'BROKEN'}")

# BREAK IT: remove "allergy" from CASES. The report is only good news now. An eval can only warn you about cases that are
# in it.
