"""
FUNDAMENTALS - Router pattern with Command (decide AND update state in one step)

Router = look at the input, pick the right specialist. In chapter 1 the decision lived in a separate
router function (conditional edge). Here is the second style: a node returns a `Command`, which bundles
  update=...  (what to write into state)   and   goto=...  (which node runs next).
One node, one return value, no separate router function. Use it when the node that figures out the answer
is the same node that knows where to go next.

Typical production use: send easy questions to a cheap/fast model and hard ones to a strong model
(saves money and latency). Here both "models" are labels so the demo stays free; in real code each branch
would build a different model client.

Rule of thumb from the LangGraph docs: Command for routing to ONE destination, Send for fan-out to many.

Read first:
  - Workflows and agents (routing): https://docs.langchain.com/oss/python/langgraph/workflows-agents
  - Microsoft, handoff / routing patterns: https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns

Run:  python topics/01_router_command.py
"""
from typing import Literal, TypedDict

from _common import get_llm_reply
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command


class State(TypedDict):
    question: str
    tier: str
    answer: str


def triage(state: State) -> Command[Literal["cheap_model", "strong_model"]]:
    # The return annotation Literal[...] tells LangGraph which nodes this node may jump to.
    q = state["question"].lower()
    hard = len(q.split()) > 10 or any(w in q for w in ("why", "design", "trade-off", "compare"))
    tier = "strong_model" if hard else "cheap_model"
    return Command(update={"tier": tier}, goto=tier)  # write state AND choose the next node


def cheap_model(state: State) -> dict:
    return {"answer": "[cheap] " + get_llm_reply(f"Answer in one short line: {state['question']}")}


def strong_model(state: State) -> dict:
    return {"answer": "[strong] " + get_llm_reply(f"Answer carefully in 2 sentences: {state['question']}")}


builder = StateGraph(State)
builder.add_node("triage", triage)
builder.add_node("cheap_model", cheap_model)
builder.add_node("strong_model", strong_model)
builder.add_edge(START, "triage")
# NOTE: no edge out of "triage" - its Command(goto=...) decides. Workers still need an edge to END.
builder.add_edge("cheap_model", END)
builder.add_edge("strong_model", END)
graph = builder.compile()

if __name__ == "__main__":
    for q in ["What is 2+2?", "Why would you design an agent as a graph instead of a chain?"]:
        out = graph.invoke({"question": q})
        print(f"{out['tier']:13} <- {q}\n   {out['answer'][:110]}")

# BREAK IT: return Command(goto="nope") from triage. Verified result: NO exception. LangGraph only prints
# "wrote to unknown channel branch:to:nope, ignoring it" and the run ends early with no answer. A silent failure
# is worse than a crash - so keep the Literal[...] annotation, and write one test per branch that asserts an
# answer was actually produced.
