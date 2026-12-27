"""
FUNDAMENTALS - Checkpointer vs store

  CHECKPOINTER - saves the state of ONE thread, automatically, after each step. Key: thread_id.
  STORE        - saves whatever you put in it, visible from EVERY thread. Key: namespace + key.

A NAMESPACE is a tuple that works like a folder path: ("users", "priya"). Inside it, each item has a key and a
dict as value. put() on an existing key replaces the item.

How does a node know WHO the user is? Through the runtime context, which your server fills from the login. Do not
take the user id from the chat text: anybody can type "I am Priya".

In production you would use PostgresStore or another database. SqliteStore (project) is the local version.

Read first:
  - LangGraph, memory: https://docs.langchain.com/oss/python/langgraph/memory

Run:  python topics/02_store_across_threads.py
"""
from dataclasses import dataclass
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore

import _common  # noqa: F401


@dataclass
class Context:
    user_id: str  # filled by the server, not by the model


class State(TypedDict, total=False):
    message: str
    nickname: str  # lives in the state, so only this thread knows it
    reply: str


def agent(state: State, runtime: Runtime[Context]) -> dict:
    folder = ("users", runtime.context.user_id)
    if state["message"].startswith("call me "):
        name = state["message"].removeprefix("call me ")
        runtime.store.put(folder, "nickname", {"value": name})  # long-term: every thread of this user
        return {"nickname": name, "reply": f"OK, {name}!"}      # short-term: this thread only
    saved = runtime.store.get(folder, "nickname")
    return {"reply": f"from the state: {state.get('nickname')} | from the store: {saved.value['value'] if saved else None}"}


builder = StateGraph(State, context_schema=Context)
builder.add_node("agent", agent)
builder.add_edge(START, "agent")
builder.add_edge("agent", END)
graph = builder.compile(checkpointer=InMemorySaver(), store=InMemoryStore())


def say(user: str, thread: str, message: str) -> None:
    result = graph.invoke({"message": message}, {"configurable": {"thread_id": thread}}, context=Context(user))
    print(f"{user:5} in {thread:9}: {message:14} -> {result['reply']}")


if __name__ == "__main__":
    say("priya", "monday", "call me Pri")
    say("priya", "monday", "who am I?")   # same thread: both know
    say("priya", "tuesday", "who am I?")  # new thread: only the store knows
    say("tom", "wednesday", "who am I?")  # another user: nobody knows

# BREAK IT: use folder = ("users",) for everybody. Tom is now called Pri: one shared folder is one shared memory.
