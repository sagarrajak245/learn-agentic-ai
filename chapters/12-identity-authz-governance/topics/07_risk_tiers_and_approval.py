"""
FUNDAMENTALS - Approval by risk

Chapter 11 showed how to do an approval safely. This topic is about WHEN to ask. Asking for everything feels safe, and it
is not: after the hundredth question, people click yes without reading. This is called APPROVAL FATIGUE.

Sort actions by two questions: how bad is a mistake, and can we undo it?
  LOW     reading, drafts                     do it, write it into the log
  MEDIUM  can be undone, small amounts        do it, tell a person, they can undo it
  HIGH    cannot be undone, or expensive      ask before
  NEVER   no approval can allow it            for example deleting the audit log

More rules:
  * The person who asked must not be the one who approves (FOUR EYES).
  * No answer means NO, after a time limit.
  * Many small actions can be one big one. Ten refunds of 49 euros are 490 euros. So also count per day.

Read first:
  - EU AI Act, article 14, human oversight: https://artificialintelligenceact.eu/article/14/

Run:  python topics/07_risk_tiers_and_approval.py
"""
from collections import Counter

import _common  # noqa: F401

NEVER = {"delete_audit_log"}
CAN_UNDO = {"change_address", "refund"}  # a refund can be booked back for a short time
MAX_SINGLE, MAX_PER_DAY = 50, 200


def tier(tool: str, euros: float, refunded_today: float) -> str:
    if tool in NEVER:
        return "never"
    if tool.startswith("get_"):
        return "low"
    if tool == "refund" and (euros > MAX_SINGLE or refunded_today + euros > MAX_PER_DAY):
        return "high"
    return "medium" if tool in CAN_UNDO else "high"  # unknown tools are high


def approved(asked_by: str, answer_by: str | None, answer: str | None) -> bool:
    if answer_by is None:  # nobody answered in time
        return False
    return answer == "yes" and answer_by != asked_by


DAY = [("get_order", 0)] * 80 + [("refund", 20)] * 6 + [("change_address", 0)] * 8 + [("refund", 49)] * 4 + \
      [("refund", 400), ("delete_customer", 0), ("delete_audit_log", 0)]

if __name__ == "__main__":
    today, tiers = 0.0, Counter()
    for tool, euros in DAY:
        t = tier(tool, euros, today)
        tiers[t] += 1
        if tool == "refund" and t == "medium":
            today += euros
        if t in ("high", "never"):
            print(f"{t:6} {tool} {euros or ''}")
    print(dict(tiers))
    print(f"questions for a person: {tiers['high']} instead of {len(DAY)}\n")

    print("Sam asks, Mia says yes :", approved("sam", "mia", "yes"))
    print("Sam asks, Sam says yes :", approved("sam", "sam", "yes"))
    print("nobody answers         :", approved("sam", None, None))

# BREAK IT: remove `or refunded_today + euros > MAX_PER_DAY`. The refunds of 49 euros all go through without a question.
# Attackers know your limits, and they stay just below them.
