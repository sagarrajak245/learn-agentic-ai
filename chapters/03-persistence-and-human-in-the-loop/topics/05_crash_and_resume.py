"""
FUNDAMENTALS - A node fails halfway: resume without redoing finished work

When a node raises, the run stops - but the checkpoints from earlier steps are already saved.
Call invoke(None, config) on the same thread and LangGraph continues from the failed step.

A detail that saves money: suppose three nodes run in PARALLEL and one fails. The results of the two that
succeeded are saved as "pending writes", so on resume ONLY the failed one runs again.

Two different tools, often confused:
  * RetryPolicy -> automatic retry right now, for short glitches (timeouts, 429s)
  * Checkpoint  -> resume later, after the retries ran out, a deploy, or a server crash

Who calls invoke(None) after a real crash? Not LangGraph by itself. You need a worker that finds unfinished
threads and restarts them (Chapter 14).

Read first:
  - Checkpointers (fault tolerance): https://docs.langchain.com/oss/python/langgraph/checkpointers
  - Akka, storing state alone is not enough: https://akka.io/guides/agent-fails-mid-task

Run:  python topics/05_crash_and_resume.py
"""
import operator
from collections import Counter
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy

calls = Counter()             # how often each node really ran
service = {"is_down": True}   # our fake outside service


class State(TypedDict):
    results: Annotated[list[str], operator.add]


def plan(state: State) -> dict:
    calls["plan"] += 1
    return {"results": ["plan"]}


def search_web(state: State) -> dict:
    calls["search_web"] += 1
    return {"results": ["web"]}


def search_docs(state: State) -> dict:
    calls["search_docs"] += 1
    if service["is_down"]:
        raise ConnectionError("docs service is down")
    return {"results": ["docs"]}


def combine(state: State) -> dict:
    calls["combine"] += 1
    return {"results": ["combined"]}


builder = StateGraph(State)
builder.add_node("plan", plan)
builder.add_node("search_web", search_web)
# Try 2 times, quickly, before giving up. ConnectionError is retried by the default policy.
builder.add_node("search_docs", search_docs, retry_policy=RetryPolicy(max_attempts=2, initial_interval=0.1))
builder.add_node("combine", combine)
builder.add_edge(START, "plan")
builder.add_edge("plan", "search_web")
builder.add_edge("plan", "search_docs")
builder.add_edge(["search_web", "search_docs"], "combine")
builder.add_edge("combine", END)
graph = builder.compile(checkpointer=InMemorySaver())

if __name__ == "__main__":
    config = {"configurable": {"thread_id": "job-1"}}
    try:
        graph.invoke({"results": []}, config)
    except ConnectionError as error:
        print("run failed   :", error)
    print("calls so far :", dict(calls))
    print("still to run :", graph.get_state(config).next)

    service["is_down"] = False  # the outage ends; maybe hours later
    print("\nresumed      :", graph.invoke(None, config)["results"])
    print("calls total  :", dict(calls))  # plan and search_web are still at 1

# BREAK IT: resume with graph.invoke({"results": []}, config) instead of None. Passing an input means "start
# a new run on this thread", so plan and search_web run (and cost) again.
