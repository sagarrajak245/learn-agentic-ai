"""
FUNDAMENTALS - Expiration and deletion

Memories go stale: "is waiting for a refund" is false next week. And users have the right to be forgotten.

EXPIRATION: give an item a time to live (TTL). In LangGraph it is counted in MINUTES. Two traps:
  * InMemoryStore does not support TTL at all.
  * With SqliteStore an expired item is NOT gone at once. It is still returned until sweep_ttl() removes it. Run
    the sweeper: store.start_ttl_sweeper() in a server, or sweep_ttl() before reading in a small script.
Also decide if reading a memory should extend its life. That is on by default (refresh_on_read).
GitHub Copilot Memory, for example, deletes memories after 90 days by default.

DELETION: "forget me" must reach every copy: the store, the saved threads (the same facts are in the old messages),
search indexes, logs and backups. Deleting only the store is the usual mistake.

Read first:
  - GitHub Copilot Memory: https://docs.github.com/en/copilot/concepts/agents/copilot-memory

Run:  python topics/05_expiry_and_deletion.py      (takes about 2 seconds, it waits for an item to expire)
"""
import sqlite3
import time
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.store.sqlite import SqliteStore

import _common  # noqa: F401

conn = sqlite3.connect(":memory:", check_same_thread=False, isolation_level=None)
store = SqliteStore(conn, ttl={"refresh_on_read": False})  # reading does not extend the life
store.setup()                                              # creates the tables
FOLDER = ("users", "priya")


def names() -> list[str]:
    return sorted(item.key for item in store.search(FOLDER))


# A one-node graph, only to have a saved thread that contains personal data.
class State(TypedDict):
    message: str


builder = StateGraph(State)
builder.add_node("chat", lambda state: {})
builder.add_edge(START, "chat")
builder.add_edge("chat", END)
saver = InMemorySaver()
graph = builder.compile(checkpointer=saver)
THREAD = {"configurable": {"thread_id": "priya-1"}}


def forget_user() -> None:
    for item in store.search(FOLDER, limit=1000):  # the default limit is 10: more items would survive!
        store.delete(item.namespace, item.key)
    saver.delete_thread("priya-1")


if __name__ == "__main__":
    store.put(FOLDER, "language", {"value": "Hindi"})                       # no TTL: stays
    store.put(FOLDER, "waiting_for_refund", {"value": True}, ttl=1 / 60)    # one second
    print("now          :", names())
    time.sleep(2.1)
    print("expired      :", names(), "<- still returned!")
    store.sweep_ttl()
    print("after a sweep:", names())

    graph.invoke({"message": "I am Priya, my phone is 555-0100"}, THREAD)
    forget_user()
    print("after forget : store", names(), "| thread", graph.get_state(THREAD).values)

# BREAK IT: remove the delete_thread line. The store is empty, but the phone number is still in the saved thread.
