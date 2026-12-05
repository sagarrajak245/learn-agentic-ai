"""
FUNDAMENTALS - Edges and the Sequential workflow

* EDGE = an arrow saying "after node A, run node B". Plain edges are ALWAYS taken.
* Several plain edges in a row = a SEQUENTIAL workflow (a pipeline / "prompt chain").
  Anthropic calls this "prompt chaining": fixed steps, each uses the previous step's output.
  Best when the task splits cleanly into known steps (draft -> review -> polish). Predictable and easy to audit.

Also shown: graph.stream(). Instead of waiting for the final answer, you watch every node's update arrive.
That is how production UIs show "Step 2 of 3..." progress.

Read first:
  - Anthropic, Building effective agents (prompt chaining): https://www.anthropic.com/engineering/building-effective-agents
  - Microsoft, sequential orchestration: https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns

Run:  python topics/02_sequential_workflow.py   (uses the LLM if GROQ_API_KEY is set, else a fake reply)
"""
from typing import TypedDict

from _common import get_llm_reply, llm_is_live
from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    topic: str
    draft: str
    polished: str


def write_draft(state: State) -> dict:
    # Step 1: produce a rough draft.
    return {"draft": get_llm_reply(f"Write one sentence about: {state['topic']}")}


def polish(state: State) -> dict:
    # Step 2: reads the output of step 1 from the shared state.
    return {"polished": get_llm_reply(f"Rewrite this more clearly: {state['draft']}")}


builder = StateGraph(State)
builder.add_node("write_draft", write_draft)
builder.add_node("polish", polish)
builder.add_edge(START, "write_draft")
builder.add_edge("write_draft", "polish")  # <- the arrow that makes it sequential
builder.add_edge("polish", END)
graph = builder.compile()

if __name__ == "__main__":
    print("LLM live:", llm_is_live())
    # stream_mode="updates" yields {node_name: what_that_node_returned} after each node finishes.
    for update in graph.stream({"topic": "why graphs help agents"}, stream_mode="updates"):
        print(update)

# BREAK IT: delete the write_draft -> polish edge and connect START to both. What changes? (Answer: they now
# run in the SAME step, in parallel. Both only see the starting state, so polish crashes with KeyError: 'draft'
# - the key does not exist yet, it is not empty. An edge is also a data dependency; order is something YOU
# declare. Nodes in one step cannot see each other's output until the step ends.)
