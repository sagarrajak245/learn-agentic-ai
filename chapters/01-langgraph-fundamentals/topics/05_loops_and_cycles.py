"""
FUNDAMENTALS - Cycles (the real reason to use LangGraph, not a plain LangChain chain)

A chain flows one way. A graph can loop BACK: a conditional edge may point at an earlier node.
Loops are how agents work: "try -> check -> not good enough? try again".

Always give a loop TWO exits:
  1) a business stop condition (e.g. quality is good, or attempts >= 3)
  2) LangGraph's safety net: recursion_limit. If a graph takes more steps than this, it raises
     GraphRecursionError instead of looping (and billing you) forever. Default is 25 steps.

LangChain vs LangGraph in one line: LangChain = building blocks (models, prompts, tools, simple pipelines);
LangGraph = the runtime that executes stateful, looping, resumable workflows. Since v1, LangChain agents
actually run on LangGraph underneath.

Read first:
  - Build sequences, branches, and loops: https://docs.langchain.com/oss/python/langgraph/graph-api-control-flow
  - LangGraph runtime (recursion limit, supersteps): https://docs.langchain.com/oss/python/langgraph/pregel

Run:  python topics/05_loops_and_cycles.py
"""
from typing import Literal, TypedDict

from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    attempts: int
    quality: int


def try_work(state: State) -> dict:
    # Pretend each attempt improves quality by 40 points.
    return {"attempts": state["attempts"] + 1, "quality": state["quality"] + 40}


def good_enough(state: State) -> Literal["try_work", "__end__"]:
    # Exit 1: quality target reached, OR we ran out of attempts.
    if state["quality"] >= 100 or state["attempts"] >= 5:
        return END
    return "try_work"  # <- loop back to an earlier node


builder = StateGraph(State)
builder.add_node("try_work", try_work)
builder.add_edge(START, "try_work")
builder.add_conditional_edges("try_work", good_enough)
graph = builder.compile()

# A deliberately broken router that never stops - to see the safety net.
broken = StateGraph(State)
broken.add_node("try_work", try_work)
broken.add_edge(START, "try_work")
broken.add_conditional_edges("try_work", lambda s: "try_work")
broken_graph = broken.compile()

if __name__ == "__main__":
    print("healthy loop:", graph.invoke({"attempts": 0, "quality": 0}))  # stops after 3 attempts
    try:
        broken_graph.invoke({"attempts": 0, "quality": 0}, config={"recursion_limit": 10})
    except GraphRecursionError:
        print("infinite loop was stopped by recursion_limit=10 (this is GOOD)")

# BREAK IT: raise attempts' cap to 1000 and set recursion_limit=1000 - you just removed your own safety net.
# In production, loops get both a budget (steps/tokens/cost) AND a limit.
