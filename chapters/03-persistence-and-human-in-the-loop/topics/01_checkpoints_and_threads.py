"""
FUNDAMENTALS - Checkpointers and threads (giving a graph a memory that outlives the process)

* CHECKPOINT   = a saved copy of the state, written after every step of the graph.
* CHECKPOINTER = the thing that saves it. You pass it to compile(checkpointer=...).
      InMemorySaver -> lost when the process ends (tests, demos)
      SqliteSaver   -> a file on disk (local apps, this chapter)
      PostgresSaver -> a real database (production, many servers)
* THREAD       = one conversation / one job. You pick a thread_id; LangGraph files checkpoints under it.
                 Same thread_id = continue. New thread_id = start fresh.

Without a checkpointer, invoke() forgets everything when it returns.
With one, the next invoke() on the same thread starts from the saved state.

Security note: thread_id decides WHOSE state is loaded. Never trust one sent by a browser without checking
that this user owns it (Chapter 12).

Read first:
  - Persistence: https://docs.langchain.com/oss/python/langgraph/persistence
  - Checkpointers: https://docs.langchain.com/oss/python/langgraph/checkpointers

Run:  python topics/01_checkpoints_and_threads.py
"""
import operator
import tempfile
from pathlib import Path
from typing import Annotated, TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    messages: Annotated[list[str], operator.add]  # reducer: new messages are appended to the saved ones


def reply(state: State) -> dict:
    return {"messages": [f"bot: I can see {len(state['messages'])} message(s)"]}


builder = StateGraph(State)
builder.add_node("reply", reply)
builder.add_edge(START, "reply")
builder.add_edge("reply", END)


def say(db_path: str, thread_id: str, text: str) -> list[str]:
    # We open the database, build the graph and close everything on EVERY call. Nothing survives in Python
    # memory between calls, so whatever is remembered must have come from the file - like after a restart.
    with SqliteSaver.from_conn_string(db_path) as saver:
        graph = builder.compile(checkpointer=saver)
        config = {"configurable": {"thread_id": thread_id}}
        return graph.invoke({"messages": [f"user: {text}"]}, config)["messages"]


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        db = str(Path(folder) / "demo.db")
        print("alice, turn 1:", say(db, "alice", "hi"))
        print("alice, turn 2:", say(db, "alice", "remember me?"))  # sees turn 1
        print("bob,   turn 1:", say(db, "bob", "hello"))           # separate thread: sees only his own

# BREAK IT: call graph.invoke(...) without the config argument. LangGraph raises ValueError, because a
# checkpointer without a thread_id does not know where to save.
