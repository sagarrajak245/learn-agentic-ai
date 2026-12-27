"""
FUNDAMENTALS - Finding the agent that caused the failure

In a team, the agent that crashes is often not the one that made the mistake. A wrong number from agent 1 travels
politely through agents 2 and 3 and explodes in agent 4. Reading only the error message, you would fix agent 4.

So record every agent step as a SPAN, and connect the spans:
  trace_id   the same for the whole job, across all agents, processes and companies
  span_id    this one step                parent_id   the step that started it
  input / output / status                 (shortened, and without secrets)
Pass the trace_id on with every handoff. If one agent forgets it, the story ends there.

How to search: go from the failure backwards and compare each output with what you know is true. The FIRST wrong output
shows you the cause. Chapter 10 does this with real tools (Langfuse, OpenTelemetry).

Read first:
  - Why do multi-agent LLM systems fail? (a list of failure types): https://arxiv.org/abs/2503.13657
  - OpenTelemetry, traces: https://opentelemetry.io/docs/concepts/signals/traces/

Run:  python topics/07_tracing_across_agents.py
"""
import itertools
from collections.abc import Callable

import _common  # noqa: F401

spans: list[dict] = []
ids = itertools.count(1)


def run_agent(name: str, work: Callable, data, trace_id: str, parent_id: int | None):
    """Runs one agent and records it, also when it fails."""
    span = {"trace_id": trace_id, "span_id": next(ids), "parent_id": parent_id, "agent": name, "input": data}
    spans.append(span)
    try:
        span["output"] = work(data, trace_id, span["span_id"])  # the ids travel with the work
        span["status"] = "ok"
        return span["output"]
    except Exception as e:
        span["output"], span["status"] = str(e), "ERROR"
        raise


# The job: refund an order of 90.00 euros. Agent 1 reads "90,00" and drops the comma.
def reader(text, trace_id, me):
    return {"amount": int(text.split()[-1].replace(",", ""))}


def converter(order, trace_id, me):
    return {"amount": order["amount"], "currency": "EUR"}


def payer(payment, trace_id, me):
    if payment["amount"] > 1000:
        raise ValueError(f"payment of {payment['amount']} refused by the bank")
    return "paid"


def lead(text, trace_id, me):
    order = run_agent("reader", reader, text, trace_id, me)
    payment = run_agent("converter", converter, order, trace_id, me)
    return run_agent("payer", payer, payment, trace_id, me)


def show(trace_id: str, parent: int | None = None, indent: int = 0) -> None:
    for s in spans:
        if s["trace_id"] == trace_id and s["parent_id"] == parent:
            print(f"   {'  ' * indent}{s['agent']:10} {s['status']:6} {s['input']} -> {s['output']}")
            show(trace_id, s["span_id"], indent + 1)


def first_wrong(trace_id: str, looks_right: Callable[[object], bool]) -> str | None:
    """The first finished step whose output is wrong. We need to know what 'right' means: that is an eval (chapter 8)."""
    for s in spans:
        if s["trace_id"] == trace_id and s["status"] == "ok" and not looks_right(s["output"]):
            return s["agent"]
    return None


if __name__ == "__main__":
    try:
        run_agent("lead", lead, "refund order A-100: 90,00", "job-1", None)
    except ValueError as e:
        print("what the error log says: payer failed,", e, "\n")
    print("what the trace says:")
    show("job-1")
    print("\nfirst wrong output came from:", first_wrong("job-1", lambda out: out["amount"] == 90))

# BREAK IT: in lead, call the converter with "job-2" instead of trace_id. Its line disappears from the trace of job-1.
# The bug is the same, but now a part of the story is missing.
