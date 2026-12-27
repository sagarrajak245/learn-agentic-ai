"""
FUNDAMENTALS - Debugging an agent with its trace

The final answer shows the symptom. The trace shows the first step that went wrong. Always read from the TOP and stop at
the first wrong step, because everything after it is only a consequence.

  WRONG TOOL       Was the right tool offered at all? Do two descriptions look alike? -> repair the descriptions
  HALLUCINATION    Compare every fact in the answer with the tool results. Is it nowhere?
                     tool result was empty or an error -> tell the agent what to do in this case
                     the fact WAS there, but wrong     -> the source is wrong, not the model
  INFINITE LOOP    The same tool with the same arguments again and again. Look at the RESULT: usually it does not say
                   what is wrong, so the model tries again                         -> better error text, plus a limit

After the repair, make the run a case in your golden dataset (chapter 8). Otherwise the bug comes back.

The checks below are simple HINTS. They tell you where to look, and they can be wrong.

Read first:
  - Anthropic, how tracing helped them to debug agents: https://www.anthropic.com/engineering/multi-agent-research-system

Run:  python topics/07_debugging_with_traces.py
"""
import re

import _common  # noqa: F401

TRACES = {
    "wrong tool": {
        "question": "Where is order A-100?",
        "tools": [("search_docs", "where is order", "Delivery takes 2 to 5 days.")],
        "answer": "Delivery takes 2 to 5 days."},
    "hallucination": {
        "question": "Where is order A-100?",
        "tools": [("get_order", "A-100", "ERROR database down")],
        "answer": "Your order arrives on Friday."},
    "infinite loop": {
        "question": "Where is order A 100?",
        "tools": [("get_order", "A 100", "ERROR")] * 4,
        "answer": "stopped: too many steps"},
    "healthy": {
        "question": "Where is order A-100?",
        "tools": [("get_order", "A-100", "arrives Friday")],
        "answer": "Your order arrives on Friday."},
}
FACTS = r"monday|tuesday|wednesday|thursday|friday|saturday|sunday|\d+"


def hints(trace: dict) -> list[str]:
    found, calls = [], trace["tools"]
    repeated = max((calls.count(c) for c in calls), default=0)
    if repeated >= 3:
        found.append(f"loop: {calls[0][0]}({calls[0][1]!r}) {repeated} times, and the result was only {calls[0][2]!r}")
    if re.search(r"\bA-\d+", trace["question"]) and "get_order" not in [name for name, _, _ in calls]:
        found.append("wrong tool: the question has an order id, but get_order was never called")
    known = " ".join([trace["question"], *(result for _, _, result in calls)]).lower()
    invented = [f for f in re.findall(FACTS, trace["answer"].lower()) if f not in known]
    if invented:
        found.append(f"hallucination? {invented} is in no tool result. The last result was {calls[-1][2]!r}")
    return found


if __name__ == "__main__":
    for name, trace in TRACES.items():
        print(f"{name}\n   answer: {trace['answer']}")
        for hint in hints(trace) or ["no hint"]:
            print("   ->", hint)

# BREAK IT: in "healthy", change the tool result to "arrives 2026-12-11", which is a Friday. The check now reports a
# hallucination although the answer is right. This is why such checks are hints, and why a person looks at the trace.
