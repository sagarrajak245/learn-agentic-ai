"""
FUNDAMENTALS - interrupt(): pause the graph and wait for a human

interrupt(payload) inside a node:
  1. stops the run and saves the state,
  2. hands `payload` to the caller (show it in a UI, Slack, email...),
  3. waits. Minutes or weeks - nothing is running and nothing is being billed.
To continue, call the graph again on the SAME thread with Command(resume=answer).
`answer` becomes the return value of interrupt().

THE SURPRISE: on resume, the node starts again FROM ITS FIRST LINE. It does not continue mid-function.
So everything above interrupt() runs twice. Keep that part free of side effects.

Three requirements: a checkpointer, a thread_id, and a payload that can be turned into JSON.

Read first:
  - Interrupts: https://docs.langchain.com/oss/python/langgraph/interrupts

Run:  python topics/03_interrupt_and_resume.py
"""
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class State(TypedDict):
    name: str
    greeting: str


def ask_name(state: State) -> dict:
    print("  [ask_name] line 1 of the node runs")          # watch: printed twice
    answer = interrupt({"question": "What is your name?"})  # first run stops here
    print("  [ask_name] continuing after the answer")       # printed once, after resume
    return {"name": answer}


def greet(state: State) -> dict:
    return {"greeting": f"Welcome, {state['name']}!"}


builder = StateGraph(State)
builder.add_node("ask_name", ask_name)
builder.add_node("greet", greet)
builder.add_edge(START, "ask_name")
builder.add_edge("ask_name", "greet")
builder.add_edge("greet", END)
graph = builder.compile(checkpointer=InMemorySaver())

if __name__ == "__main__":
    config = {"configurable": {"thread_id": "signup-7"}}

    print("1) start")
    paused = graph.invoke({"name": "", "greeting": ""}, config)
    print("   paused with:", paused["__interrupt__"][0].value)
    print("   waiting at :", graph.get_state(config).next)

    print("2) resume")
    print("   final:", graph.invoke(Command(resume="Asha"), config))

# BREAK IT: wrap interrupt() in `try: ... except Exception: answer = "nobody"`. The graph never pauses:
# interrupt() works by raising a special exception, and you just swallowed it. The script then fails with
# KeyError: '__interrupt__', because there is no pause to show.
