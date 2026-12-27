"""
FUNDAMENTALS - Human intervention rate

How often does a person have to step in? There are different kinds, and they mean different things:

  APPROVAL    the agent asked before a risky step (chapter 2)    -> planned
  ESCALATION  the agent gave the case to a person                -> honest, but look for patterns
  CORRECTION  a person changed the result afterwards             -> the agent was WRONG
  COME BACK   the customer writes again about the same thing     -> it was not really solved

Zero is not the goal. An agent that never asks may simply be doing wrong things quietly. Look for the reason behind the
number, and always read it together with the corrections.

Watch the approvals too:
  * If people approve 99.9%, they probably click without reading. Then the check protects nobody. Ask less often, but
    for the really risky cases.
  * If they reject a lot, the agent suggests bad things.

Come-backs are only visible later. So a task is "resolved" only after some time without a new message. Intercom, for
example, waits 48 hours in chats before it charges for a resolution. Yesterday's number is always too good.

Read first:
  - Intercom, what counts as a resolution: https://www.intercom.com/help/en/articles/8205718-fin-ai-agent-resolutions

Run:  python topics/07_human_intervention_rate.py
"""
import _common  # noqa: F401

WEEKS = {  # 1000 tasks each
    "week 1, careful agent": {"escalated": 200, "corrected": 10, "came back": 20, "approved": 90, "rejected": 10},
    "week 2, brave agent": {"escalated": 40, "corrected": 90, "came back": 110, "approved": 99, "rejected": 0},
}


def really_solved(week: dict[str, int], n: int = 1000) -> int:
    """Without any help from a person, and still solved some days later. (Here no task is in two groups.)"""
    return n - week["escalated"] - week["corrected"] - week["came back"]


if __name__ == "__main__":
    for name, w in WEEKS.items():
        print(name)
        print(f"   not escalated : {(1000 - w['escalated']) / 1000:.0%}   <- the number on the marketing slide")
        print(f"   really solved : {really_solved(w) / 1000:.0%}")
        print(f"   wrong or came back, not noticed by the agent: {w['corrected'] + w['came back']}")
        share = w["approved"] / (w["approved"] + w["rejected"])
        print(f"   approvals said yes: {share:.0%}{'   <- does anybody read them?' if share > 0.98 else ''}")
    # Week 2 looks better on the slide. In truth nearly the same number is solved, and 200 customers got a bad result
    # that nobody noticed at first.

# BREAK IT: set "corrected" and "came back" to 0 in week 2. That is what your dashboard shows if you do not measure them.
# The brave agent now looks like a big success.
