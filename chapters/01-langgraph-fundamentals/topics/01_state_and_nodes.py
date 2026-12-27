"""
FUNDAMENTALS - State and Nodes (the two things every LangGraph graph is made of)

* STATE  = one shared notebook. A typed dict that every step can read from.
* NODE   = a plain Python function: it READS the state and RETURNS only the keys it wants to change.
           LangGraph merges that small update into the notebook for you.
* GRAPH  = nodes + the arrows between them. START and END are built-in markers for "begin" / "finish".

Mental model:   input --> [state notebook] --> node --> (update merged) --> node --> ... --> final state

Why LangGraph here instead of just calling functions one after another?
Because once the graph exists, LangGraph can give you checkpoints, pausing, streaming and retries for free
(later chapters). The shape you learn today is the foundation of all of that.

Read first:
  - Graph API overview (state, nodes, edges): https://docs.langchain.com/oss/python/langgraph/graph-api
  - Define and update state:                 https://docs.langchain.com/oss/python/langgraph/graph-api-state

Run:  python topics/01_state_and_nodes.py
"""
from typing import TypedDict

from langgraph.graph import END, START, StateGraph


# 1) The state "schema": which keys exist and what type they hold.
class State(TypedDict):
    name: str
    greeting: str


# 2) A node: takes the current state, returns ONLY what changed.
def make_greeting(state: State) -> dict:
    return {"greeting": f"Hello, {state['name']}!", "name": state["name"]}  # we can return unchanged keys too, but it's not required


# 3) Build the graph: register the node, then draw START -> node -> END.
builder = StateGraph(State)
builder.add_node("make_greeting", make_greeting)
builder.add_edge(START, "make_greeting")
builder.add_edge("make_greeting", END)

# 4) compile() freezes the blueprint into something runnable.
graph = builder.compile()

if __name__ == "__main__":
    # 5) invoke() = run once. We only provide the keys we know; the node fills in the rest.
    result = graph.invoke({"name": "Sagar"})
    print(result)  # {'name': 'Sagar', 'greeting': 'Hello, Sagar!'}

# BREAK IT: make the node return {"greting": "typo"} (misspelled key). LangGraph raises an error, because
# the key is not in the State schema. Your schema is a contract - that is the point of typed state.
