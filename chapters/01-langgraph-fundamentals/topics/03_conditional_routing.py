"""
FUNDAMENTALS - Conditional edges (routing = the "if/else" of a graph)

A conditional edge = a small ROUTER FUNCTION that looks at the state and returns the NAME of the next step.
This is the "Router" pattern: classify first, then send the work to the right specialist.

Production feel: a support bot first decides "billing question or technical question?", then hands off to the
billing flow or the technical flow. Cheap routing step first, expensive specialist second.

Tip: the router should be a plain, cheap, testable function. Even when an LLM makes the decision, keep the
LLM call in a normal node that writes e.g. state["category"], and let the router just read that value.

Read first:
  - Build sequences, branches, and loops: https://docs.langchain.com/oss/python/langgraph/graph-api-control-flow
  - Anthropic, routing: https://www.anthropic.com/engineering/building-effective-agents

Run:  python topics/03_conditional_routing.py
"""
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    question: str
    category: str
    answer: str


def classify(state: State) -> dict:
    # A real system might use an LLM here. A keyword rule keeps the demo free and deterministic.
    q = state["question"].lower()
    category = "billing" if ("invoice" in q or "refund" in q) else "technical"
    return {"category": category}


def route(state: State) -> Literal["billing_agent", "tech_agent"]:
    # The router ONLY reads state and returns a node name. No side effects.
    return "billing_agent" if state["category"] == "billing" else "tech_agent"


def billing_agent(state: State) -> dict:
    return {"answer": "Billing team: I will check your invoice."}


def tech_agent(state: State) -> dict:
    return {"answer": "Tech team: let's look at your error logs."}


builder = StateGraph(State)
builder.add_node("classify", classify)
builder.add_node("billing_agent", billing_agent)
builder.add_node("tech_agent", tech_agent)
builder.add_edge(START, "classify")
# After "classify", call route(); whatever name it returns is the next node.
builder.add_conditional_edges("classify", route)
builder.add_edge("billing_agent", END)
builder.add_edge("tech_agent", END)
graph = builder.compile()

if __name__ == "__main__":
    for q in ["I need a refund for my invoice", "The app crashes on login"]:
        print(q, "->", graph.invoke({"question": q})["answer"])

# BREAK IT: make route() return a name that is not a node (e.g. "sales_agent"). LangGraph fails at run time.
# Using Literal[...] return types lets LangGraph (and your editor) know the possible destinations up front.
