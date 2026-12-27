"""
FUNDAMENTALS - Planning and execution (make a plan first, then do the steps)

Instead of letting the model improvise every move, split the job:
  PLANNER   turns a goal into an ordered list of small steps (once).
  EXECUTOR  does ONE step per loop, appending the result to state.
  FINALIZER combines the results.

Why: the plan is visible state you can log, show to a human for approval (Chapter 3), re-plan, or resume
from. Each executor call has a tiny, focused prompt. Weakness: a bad plan wastes the whole run, so
production systems validate/cap the plan and often allow ONE re-plan if a step fails.

Guards used here: the plan is parsed defensively, capped at MAX_STEPS items, and has a fixed fallback.

Read first:
  - Anthropic, orchestrator-workers & agents: https://www.anthropic.com/engineering/building-effective-agents
  - Microsoft, planning-style (manager) orchestration: https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns

Run:  python topics/05_planner_executor.py
"""
import operator
import re
from typing import Annotated, Literal, TypedDict

from _common import get_llm_reply, llm_is_live
from langgraph.graph import END, START, StateGraph

MAX_STEPS = 4
FALLBACK_PLAN = ["Pick a date", "Pick a venue", "Send invitations"]


class State(TypedDict):
    goal: str
    plan: list[str]
    cursor: int                                  # index of the next step to run
    results: Annotated[list[str], operator.add]
    summary: str


def planner(state: State) -> dict:
    if not llm_is_live():
        return {"plan": FALLBACK_PLAN, "cursor": 0}
    raw = get_llm_reply(f"Break this goal into {MAX_STEPS} short numbered steps, one per line, no extra text: {state['goal']}")
    # Defensive parse: keep lines that start with a number, strip the numbering, cap the length.
    steps = [re.sub(r"^\s*\d+[.)]\s*", "", ln).strip() for ln in raw.splitlines() if re.match(r"^\s*\d+[.)]", ln)]
    return {"plan": steps[:MAX_STEPS] or FALLBACK_PLAN, "cursor": 0}


def executor(state: State) -> dict:
    step = state["plan"][state["cursor"]]
    result = get_llm_reply(f"Do this step for the goal '{state['goal']}' in ONE sentence: {step}")
    return {"results": [f"{state['cursor'] + 1}. {step} -> {result}"], "cursor": state["cursor"] + 1}


def more_steps(state: State) -> Literal["executor", "finalize"]:
    return "executor" if state["cursor"] < len(state["plan"]) else "finalize"


def finalize(state: State) -> dict:
    return {"summary": f"Done {len(state['results'])} steps for: {state['goal']}"}


builder = StateGraph(State)
builder.add_node("planner", planner)
builder.add_node("executor", executor)
builder.add_node("finalize", finalize)
builder.add_edge(START, "planner")
builder.add_edge("planner", "executor")
builder.add_conditional_edges("executor", more_steps)  # loop until the plan is exhausted
builder.add_edge("finalize", END)
graph = builder.compile()

if __name__ == "__main__":
    out = graph.invoke({"goal": "Plan a team offsite", "plan": [], "cursor": 0, "results": [], "summary": ""})
    print("PLAN:", out["plan"])
    for r in out["results"]:
        print(" ", r[:130])
    print(out["summary"])

# BREAK IT: make the planner return an empty list ([]). executor then indexes plan[0] and crashes.
# Validate the plan (non-empty, capped, each step a string) BEFORE executing it.
