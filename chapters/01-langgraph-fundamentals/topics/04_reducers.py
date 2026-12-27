"""
FUNDAMENTALS - Reducers (how updates are MERGED into state)

By default, when a node returns {"x": 5}, the new value REPLACES the old one. Fine for a single answer,
but wrong for a list that should grow (chat messages, collected results, logs).

A REDUCER is a rule attached to a key: "when an update arrives, combine it with the old value like THIS".
You attach it with Annotated[type, reducer_function].

  - no reducer        -> overwrite
  - operator.add      -> list + list = longer list (append)
  - custom function   -> any merge you want (e.g. keep the max, de-duplicate)
  - add_messages      -> LangGraph's built-in reducer for chat message lists (merges by message id)

Why it matters in production: reducers are what make PARALLEL nodes safe. If two nodes write the same key
at the same time, the reducer decides how both results are combined instead of one silently winning.

Read first:
  - State & reducers: https://docs.langchain.com/oss/python/langgraph/graph-api-state

Run:  python topics/04_reducers.py
"""
import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph


def keep_max(old: int, new: int) -> int:
    # A custom reducer: always keep the bigger number.
    return max(old, new)


class State(TypedDict):
    last_note: str                              # no reducer: overwritten each time
    all_notes: Annotated[list, operator.add]    # reducer: appended each time
    best_score: Annotated[int, keep_max]        # custom reducer


def step_a(state: State) -> dict:
    return {"last_note": "A", "all_notes": ["A"], "best_score": 7}


def step_b(state: State) -> dict:
    return {"last_note": "B", "all_notes": ["B"], "best_score": 3}


builder = StateGraph(State)
builder.add_node("step_a", step_a)
builder.add_node("step_b", step_b)
builder.add_edge(START, "step_a")
builder.add_edge("step_a", "step_b")
builder.add_edge("step_b", END)
graph = builder.compile()

if __name__ == "__main__":
    out = graph.invoke({"last_note": "", "all_notes": [], "best_score": 0})
    print(out)
    # last_note  = 'B'        (overwritten - A is gone)
    # all_notes  = ['A','B']  (appended - nothing lost)
    # best_score = 7          (custom rule kept the max)

# BREAK IT: remove Annotated[...] from all_notes. Now all_notes ends as ['B'] - history silently lost.
# That "silent overwrite" is one of the most common LangGraph bugs.
