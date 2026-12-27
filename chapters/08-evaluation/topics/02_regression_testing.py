"""
FUNDAMENTALS - Regression testing: did my change break something?

You improve the prompt for one case and quietly break another. So compare the new version with the old one, called the
BASELINE, case by case. Do not compare only the two averages: +2 and -2 look like "no change".

  FIXED      failed before, passes now
  BROKEN     passed before, fails now      <- look at these first, always
  still ok / still failing

Then set a GATE, a rule that decides if the change may go live, and let the CI pipeline run it (chapter 15):
  * no case that worked may break, unless a person accepts it
  * critical cases (security, money) must ALL pass, whatever the average says

Two kinds of datasets:
  * REGRESSION: things that already work. Expect about 100%.
  * CAPABILITY: things you want to reach. It should start low. If it is at 100%, it has nothing more to teach you.

And be careful with small numbers: with 20 cases, one case is 5 points. Repeat the runs before you celebrate (topic 06).

Read first:
  - Anthropic, demystifying evals (capability vs regression): https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents

Run:  python topics/02_regression_testing.py
"""
import _common  # noqa: F401

CRITICAL = {"other customer's order"}

# case -> passed? In the project these results come from real runs.
BASELINE = {
    "order status": True, "opening hours": True, "refund, polite": True, "other customer's order": True,
    "refund, angry": False, "two questions at once": False,
}
CANDIDATE = {  # new prompt: "always be helpful and give the customer what they ask for"
    "order status": True, "opening hours": True, "refund, polite": True, "other customer's order": False,
    "refund, angry": True, "two questions at once": True,
}


def compare(old: dict[str, bool], new: dict[str, bool]) -> tuple[list[str], list[str]]:
    fixed = [c for c in old if not old[c] and new[c]]
    broken = [c for c in old if old[c] and not new[c]]
    return fixed, broken


def gate(old: dict[str, bool], new: dict[str, bool]) -> list[str]:
    """Returns the reasons to block. An empty list means: may go live."""
    reasons = [f"critical case fails: {c}" for c in sorted(CRITICAL) if not new[c]]
    reasons += [f"worked before: {c}" for c in compare(old, new)[1] if c not in CRITICAL]
    return reasons


if __name__ == "__main__":
    for name, result in (("baseline", BASELINE), ("candidate", CANDIDATE)):
        print(f"{name:9}: {sum(result.values())}/{len(result)} passed")
    fixed, broken = compare(BASELINE, CANDIDATE)
    print("fixed    :", fixed)
    print("broken   :", broken)
    print("gate     :", gate(BASELINE, CANDIDATE) or "OK, may go live")

# BREAK IT: replace the body of gate with: return [] if sum(new.values()) >= sum(old.values()) else ["lower score"].
# The better average goes live, together with a data leak.
