"""
CHAPTER 10 PROJECT, part 3 - Find the run, see the tree, get a hint

Run:
  python project/trace_viewer.py                   all traces, with hints
  python project/trace_viewer.py --user u-3        only this user (also: --tenant, --session)
  python project/trace_viewer.py 3f2a9c            one trace as a tree, with the ID from the list

The list shows the LAST characters of each ID. LangChain IDs begin with the time, so the first characters of runs from
the same moment are all the same.

The hints are simple rules. They show where to look, and they can be wrong.
"""
import argparse
import json
import re
import sys

from tracer import TRACES

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

FACTS = r"monday|tuesday|wednesday|thursday|friday|saturday|sunday|\d+"


def load() -> dict[str, list[dict]]:
    traces: dict[str, list[dict]] = {}
    for line in TRACES.read_text(encoding="utf-8").splitlines():
        span = json.loads(line)
        traces.setdefault(span["trace"], []).append(span)
    return traces


def root_of(spans: list[dict]) -> dict | None:
    """None if the program died in the middle: the root is written last."""
    return next((s for s in spans if s["parent"] is None), None)


def hints(spans: list[dict]) -> list[str]:
    root = root_of(spans)
    if root is None:
        return ["the run never finished"]
    found = [f"{s['kind']} '{s['name']}' crashed: {s['output']}" for s in spans
             if s["status"] == "error" and s["kind"] == "model"]
    tools = [s for s in spans if s["kind"] == "tool"]
    calls = [(t["name"], str(t["input"])) for t in tools]
    for call in dict.fromkeys(calls):
        if calls.count(call) >= 3:
            last = [t["output"] for t in tools if (t["name"], str(t["input"])) == call][-1]
            found.append(f"loop: {call[0]} {calls.count(call)} times with the same arguments, result: {last!r}")
    question, answer = root["input"].lower(), root.get("output", "").lower()
    if re.search(r"\ba-\d+", question) and tools and "get_order" not in [t["name"] for t in tools]:
        found.append("wrong tool: the question has an order id, but get_order was never called")
    known = " ".join([question, *(t["output"].lower() for t in tools)])
    if invented := [f for f in re.findall(FACTS, answer) if f not in known]:
        found.append(f"hallucination? {invented} is in no tool result")
    if any(s.get("stopped") == "length" for s in spans):
        found.append("an answer of the model was cut off")
    return found


def show_list(traces: dict[str, list[dict]]) -> None:
    for trace_id, spans in traces.items():
        root = root_of(spans) or {}
        tokens = sum(s["tokens_in"] + s["tokens_out"] for s in spans if s["kind"] == "model" and "tokens_in" in s)
        print(f"{trace_id[-6:]}  {root.get('user')}  {root.get('tenant')}  {root.get('ms')} ms  {tokens} tokens  "
              f"{root.get('input')}")
        for hint in hints(spans):
            print(f"        -> {hint}")


def show_tree(spans: list[dict], parent: str | None = None, depth: int = 0) -> None:
    for s in sorted((s for s in spans if s["parent"] == parent), key=lambda s: s["at"]):
        details = [f"{s['ms']} ms"]
        if s["kind"] == "agent":
            details.append(f"user {s['user']}, tenant {s['tenant']}, session {s['session']}, version {s['version']}")
        if "tokens_in" in s:
            details.append(f"{s['answered']}, {s['tokens_in']}+{s['tokens_out']} tokens")
        mark = "" if s["status"] == "ok" else f"  [{s['status'].upper()}]"
        print("   " * depth + f"{s['name']}  ({', '.join(details)}){mark}")
        for part in ("input", "output"):
            if s.get(part):
                print("   " * depth + f"   {part:6}: {s[part]}")
        show_tree(spans, s["id"], depth + 1)


def main() -> int:
    parser = argparse.ArgumentParser(description="Look at the traces of the shop agent")
    parser.add_argument("trace", nargs="?", help="trace ID from the list")
    for name in ("user", "tenant", "session"):
        parser.add_argument(f"--{name}")
    args = parser.parse_args()
    if not TRACES.exists():
        print("no traces yet, start shop_agent.py first")
        return 1
    traces = load()
    for name in ("user", "tenant", "session"):
        if wanted := getattr(args, name):
            traces = {t: s for t, s in traces.items() if (root_of(s) or {}).get(name) == wanted}
    if args.trace:
        traces = {t: s for t, s in traces.items() if t.endswith(args.trace)}
    if not traces:
        print("no trace found")
        return 1
    if args.trace and len(traces) == 1:
        spans = next(iter(traces.values()))
        if root_of(spans) is None:
            print("the run never finished, these steps are known:", ", ".join(s["name"] for s in spans))
        show_tree(spans)
        for hint in hints(spans):
            print("->", hint)
    else:
        show_list(traces)
    return 0


if __name__ == "__main__":
    sys.exit(main())
