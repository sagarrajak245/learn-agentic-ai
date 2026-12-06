"""
FUNDAMENTALS - Streaming (show progress while the graph is still running)

graph.stream(...) can emit different kinds of events; pick with stream_mode (or a list of modes):
  "values"   the FULL state after every step          (simple UIs: redraw everything)
  "updates"  only what each node just changed         (progress logs, "step 2 of 4")
  "custom"   anything YOU emit with get_stream_writer (progress %, partial results, "searching...")
  "messages" LLM tokens as they are generated         (typing effect in a chat UI; needs a model call)

Why it matters: agent runs take seconds to minutes. Users forgive slow, they do not forgive silent.
Streaming is also how a server pushes progress over SSE/WebSockets (Chapter 14).

Read first:
  - Streaming: https://docs.langchain.com/oss/python/langgraph/streaming

Run:  python topics/07_streaming_modes.py
"""
import time
from typing import TypedDict

from _common import get_llm_reply, llm_is_live
from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    items: list[str]
    done: int
    answer: str


def process(state: State) -> dict:
    write = get_stream_writer()           # a function that pushes custom events to the caller
    for i, item in enumerate(state["items"], start=1):
        time.sleep(0.05)                  # pretend work
        write({"progress": f"{i}/{len(state['items'])}", "item": item})
    return {"done": len(state["items"])}


def answer(state: State) -> dict:
    return {"answer": get_llm_reply("Say 'ready' in 3 words.")}


builder = StateGraph(State)
builder.add_node("process", process)
builder.add_node("answer", answer)
builder.add_edge(START, "process")
builder.add_edge("process", "answer")
builder.add_edge("answer", END)
graph = builder.compile()

if __name__ == "__main__":
    init = {"items": ["a", "b", "c"], "done": 0, "answer": ""}
    for mode in ("values", "updates", "custom"):
        print(f"\n--- stream_mode={mode!r} ---")
        for chunk in graph.stream(init, stream_mode=mode):
            print(str(chunk)[:110])

    print("\n--- several modes at once -> (mode, chunk) tuples ---")
    for mode, chunk in graph.stream(init, stream_mode=["updates", "custom"]):
        print(mode, "|", str(chunk)[:90])

    if llm_is_live():
        print("\n--- stream_mode='messages' (tokens) ---")
        for token, meta in graph.stream(init, stream_mode="messages"):
            text = getattr(token, "content", "")
            if text:  # reasoning models emit many empty chunks first - skip them
                print(repr(text), end=" ")
        print()

# BREAK IT: call get_stream_writer() but stream with stream_mode="updates" only. Your custom events vanish -
# "custom" must be requested by the caller, or nothing is delivered.
