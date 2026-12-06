"""
FUNDAMENTALS - Subgraphs (a graph used as a node inside another graph)

Once a workflow grows, you do not want one giant graph. A SUBGRAPH is a complete compiled graph with its OWN
state and internal steps, plugged into a parent graph as a single node.

Why: reuse (same "cleaner" subgraph in many parents), team ownership (one team owns the child), and
isolation (child's scratch keys do not pollute the parent's state).

State mapping, the part people trip on:
  * If parent and child state share key names, those keys flow in and out automatically (used below: `text`, `word_count`).
  * If the schemas are different, write a small wrapper node that calls child.invoke(...) and maps keys by hand.
Streaming: by default you only see the parent's steps. Pass subgraphs=True to also see inside the child.

Read first:
  - Subgraphs: https://docs.langchain.com/oss/python/langgraph/use-subgraphs
  - Streaming (subgraph output): https://docs.langchain.com/oss/python/langgraph/streaming

Run:  python topics/06_subgraphs.py
"""
from typing import TypedDict

from langgraph.graph import END, START, StateGraph


# ---------------------------------------------------------------- the CHILD graph (text cleaner)
class ChildState(TypedDict):
    text: str          # shared with the parent
    word_count: int    # shared with the parent
    scratch: str       # PRIVATE to the child - the parent never sees this


def strip_spaces(s: ChildState) -> dict:
    return {"scratch": " ".join(s["text"].split())}


def count_words(s: ChildState) -> dict:
    return {"text": s["scratch"], "word_count": len(s["scratch"].split())}


child_b = StateGraph(ChildState)
child_b.add_node("strip_spaces", strip_spaces)
child_b.add_node("count_words", count_words)
child_b.add_edge(START, "strip_spaces")
child_b.add_edge("strip_spaces", "count_words")
child_b.add_edge("count_words", END)
child = child_b.compile()


# ---------------------------------------------------------------- the PARENT graph
class ParentState(TypedDict):
    text: str
    word_count: int
    report: str


def intake(s: ParentState) -> dict:
    return {"text": s["text"]}  # (a real parent would validate / fetch here)


def report(s: ParentState) -> dict:
    return {"report": f"'{s['text']}' has {s['word_count']} words"}


parent_b = StateGraph(ParentState)
parent_b.add_node("intake", intake)
parent_b.add_node("cleaner", child)   # <- the compiled child graph IS a node
parent_b.add_node("report", report)
parent_b.add_edge(START, "intake")
parent_b.add_edge("intake", "cleaner")
parent_b.add_edge("cleaner", "report")
parent_b.add_edge("report", END)
parent = parent_b.compile()

if __name__ == "__main__":
    start = {"text": "  hello    graphs   world  ", "word_count": 0, "report": ""}
    print("final:", parent.invoke(start))
    print("\n-- streaming WITH subgraphs=True (namespace tells you which graph spoke) --")
    for namespace, update in parent.stream(start, stream_mode="updates", subgraphs=True):
        where = "parent" if namespace == () else "child:" + "/".join(namespace)
        print(f"[{where[:28]:28}] {update}")

# BREAK IT: rename `word_count` in ChildState only. The key stops flowing back and the parent's word_count
# stays 0 - silently. Shared key names ARE the contract between parent and child.
