"""
FUNDAMENTALS - Tool failure rate

An agent is only as good as its tools. If a tool fails, the agent often still answers something, so nobody sees an error.
Count per tool: calls, failures, and the KIND of failure, because each kind has another owner:

  timeout, 5xx            the other system is ill            -> its team, plus retries (topic 06)
  bad arguments           the MODEL called it wrong          -> improve name, description, schema (chapter 6)
  no permission           the user may not do it             -> normal, but a sudden jump can be an attack
  empty result            not an error, and still suspicious -> a search that always finds nothing is broken

Two numbers belong together:
  * failure rate of the tool = failed calls / calls
  * damage                   = how many TASKS ended badly after a failure of this tool

Tool names must come from a fixed list. If a model invents a tool, count it as "unknown tool". Otherwise your chart gets
a new line for every invented name.

Read first:
  - Google SRE book, the four golden signals: https://sre.google/sre-book/monitoring-distributed-systems/

Run:  python topics/05_tool_failure_rate.py
"""
from collections import Counter, defaultdict

import _common  # noqa: F401

KNOWN = {"get_order", "search_docs", "refund"}

# (tool, result, did the task end well?) times how often it happened
CALLS = (
    [("get_order", "ok", True)] * 480 + [("get_order", "timeout", True)] * 20
    + [("refund", "ok", True)] * 60 + [("refund", "bad arguments", False)] * 20
    + [("search_docs", "ok", True)] * 30 + [("search_docs", "empty", False)] * 70
    + [("getOrder", "unknown", True)] * 2 + [("lookup_order_v2", "unknown", False)] * 1
)


def table(calls: list[tuple]) -> dict[str, list[tuple]]:
    by_tool = defaultdict(list)
    for tool, result, ended_well in calls:
        by_tool[tool if tool in KNOWN else "unknown tool"].append((result, ended_well))
    return by_tool


if __name__ == "__main__":
    print("tool         | calls | not ok | tasks lost after it | kinds")
    for tool, calls in table(CALLS).items():
        bad = [(r, well) for r, well in calls if r != "ok"]
        lost = sum(not well for _, well in bad)
        kinds = dict(Counter(r for r, _ in bad))
        print(f"{tool:12} | {len(calls):5} | {len(bad) / len(calls):6.0%} | {lost:19} | {kinds}")
    # get_order has 20 timeouts and no damage: the retry worked. search_docs never "fails", and it loses the most tasks.

# BREAK IT: in the line `bad = ...`, treat "empty" as ok: if r not in ("ok", "empty"). search_docs is now perfect with
# 0%, and 70 lost tasks have disappeared from your dashboard.
