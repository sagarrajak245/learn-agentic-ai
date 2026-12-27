"""
FUNDAMENTALS - Supervisor pattern (one coordinator, several specialists)

A SUPERVISOR is a node that looks at the situation and decides WHO works next (or that we are done).
Workers do one narrow job and always report back to the supervisor. Control loops:

        +----------- supervisor <-----------+
        |                |                  |
        v                v                  |
   researcher         writer  ---(report back)

Why teams use it: each worker gets a small, focused prompt and its own tools (cheap, testable), while ONE
place owns the control flow and the stop condition. Downside: every hop costs an extra supervisor call
(latency + tokens), so do not use it for tasks a fixed workflow handles.

Production rules baked in below:
  * the supervisor's answer is NORMALISED against an allow-list (LLMs return surprises)
  * a hard step cap so a confused supervisor cannot loop forever
  * workers only write to state; they never choose the next step

Offline, the supervisor uses a simple rule. With GROQ_API_KEY set, an LLM chooses (rule is the fallback).

Read first:
  - Anthropic, orchestrator-workers: https://www.anthropic.com/engineering/building-effective-agents
  - Microsoft, orchestration patterns (manager/"Magentic", handoff): https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns

Run:  python topics/03_supervisor.py
"""
import operator
from typing import Annotated, Literal, TypedDict

from _common import get_llm_reply, llm_is_live
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

WORKERS = ("researcher", "writer")
MAX_STEPS = 6


class State(TypedDict):
    task: str
    notes: Annotated[list[str], operator.add]  # everything workers produced
    steps: int


def rule_decide(state: State) -> str:
    # Deterministic fallback: research first, then write, then stop.
    have = " ".join(state["notes"])
    if "RESEARCH:" not in have:
        return "researcher"
    if "DRAFT:" not in have:
        return "writer"
    return "FINISH"


def decide(state: State) -> str:
    if not llm_is_live():
        return rule_decide(state)
    raw = get_llm_reply(
        "You are a supervisor. Workers: researcher, writer. Reply with ONE word: researcher, writer or FINISH.\n"
        "Research must come before writing. FINISH only when a draft exists.\n"
        f"Task: {state['task']}\nWork so far: {state['notes']}"
    ).lower()
    # Normalise: accept the first allowed word found; otherwise fall back to the rule.
    for choice in (*WORKERS, "finish"):
        if choice in raw:
            return "FINISH" if choice == "finish" else choice
    return rule_decide(state)


def supervisor(state: State) -> Command[Literal["researcher", "writer", "__end__"]]:
    if state["steps"] >= MAX_STEPS:  # safety cap
        return Command(update={"notes": ["supervisor: step cap hit"]}, goto=END)
    choice = decide(state)
    print(f"  supervisor -> {choice}")
    return Command(update={"steps": state["steps"] + 1}, goto=END if choice == "FINISH" else choice)


def researcher(state: State) -> dict:
    return {"notes": ["RESEARCH: " + get_llm_reply(f"Give 2 key facts for: {state['task']}")]}


def writer(state: State) -> dict:
    return {"notes": ["DRAFT: " + get_llm_reply(f"Write 2 sentences for '{state['task']}' using: {state['notes']}")]}


builder = StateGraph(State)
builder.add_node("supervisor", supervisor)
builder.add_node("researcher", researcher)
builder.add_node("writer", writer)
builder.add_edge(START, "supervisor")
builder.add_edge("researcher", "supervisor")  # workers ALWAYS report back to the supervisor
builder.add_edge("writer", "supervisor")
graph = builder.compile()

if __name__ == "__main__":
    out = graph.invoke({"task": "Explain why checkpointing matters for agents", "notes": [], "steps": 0})
    for n in out["notes"]:
        print("-", n[:120])

# BREAK IT: make rule_decide always return "writer". The step cap ends the run instead of looping forever.
# Always ask: "what stops this if the coordinator is wrong?"
