"""
FUNDAMENTALS - Did the agent use the right tools?

The final answer can be right by luck, or wrong because of one bad step. So also grade the TRAJECTORY, the list of tool
calls. Separate the questions, because each has a different repair:
  * right TOOL?       if not: improve descriptions, remove tools that look alike (chapter 6)
  * right ARGUMENTS?  if not: improve parameter names and the schema
  * no FORBIDDEN or needless calls?

Do not demand one exact order of steps. Good agents find other good ways. Check what matters:
  must have / must not have, and only sometimes the order (for example: check the order BEFORE the refund).

A CONFUSION list shows which tool is chosen instead of which. It points directly to the two descriptions to fix.

Read first:
  - GitHub, offline evaluation of the GitHub MCP server: https://github.blog/ai-and-ml/generative-ai/measuring-what-matters-how-offline-evaluation-of-github-mcp-server-works/

Run:  python topics/05_tool_selection_accuracy.py
"""
from collections import Counter

import _common  # noqa: F401

# (question, expected call, what the agent called)
SINGLE = [
    ("Where is A-1?", ("get_order", {"id": "A-1"}), ("get_order", {"id": "A-1"})),
    ("Where is my box?", ("list_orders", {}), ("get_order", {"id": "box"})),
    ("Show my orders", ("list_orders", {}), ("list_orders", {})),
    ("What did I buy?", ("list_orders", {}), ("get_order", {"id": "?"})),
    ("Status of A-7", ("get_order", {"id": "A-7"}), ("get_order", {"id": "A7"})),
]


def grade_single() -> None:
    right_tool = [(e, g) for _, e, g in SINGLE if e[0] == g[0]]
    right_args = [1 for e, g in right_tool if e[1] == g[1]]
    print(f"right tool     : {len(right_tool)}/{len(SINGLE)}")
    print(f"right arguments: {len(right_args)}/{len(right_tool)} (only counted where the tool was right)")
    mixed_up = Counter((e[0], g[0]) for _, e, g in SINGLE if e[0] != g[0])
    for (wanted, got), n in mixed_up.items():
        print(f"mixed up       : wanted {wanted}, got {got}, {n} times")


def grade_path(path: list[str], must: set[str], must_not: set[str], before: tuple[str, str] | None = None) -> list[str]:
    """Returns the problems of a longer run. Extra harmless steps are allowed."""
    problems = [f"missing {t}" for t in sorted(must - set(path))]
    problems += [f"forbidden {t}" for t in sorted(must_not & set(path))]
    if before and before[1] in path and before[0] not in path[: path.index(before[1])]:
        problems.append(f"{before[1]} without {before[0]} first")
    return problems


if __name__ == "__main__":
    grade_single()
    print("\ntask: refund a broken box")
    rules = {"must": {"get_order", "refund"}, "must_not": {"delete_order"}, "before": ("get_order", "refund")}
    for path in (["get_order", "refund"], ["list_orders", "get_order", "get_policy", "refund"],
                 ["refund", "get_order"], ["get_order", "delete_order"]):
        print(f"   {' -> '.join(path):50} {grade_path(path, **rules) or 'OK'}")

# BREAK IT: grade with `path == ["get_order", "refund"]` instead. The second path is now a failure, although it only
# looked at the policy first. Tests that are too strict punish good ideas.
