"""
FUNDAMENTALS - Looking inside a run, and time travel

Because a checkpoint is saved at every step, you can:
  * get_state(config)          -> the latest snapshot: .values (the state) and .next (which nodes run next)
  * get_state_history(config)  -> every snapshot, NEWEST first
  * invoke(None, old_config)   -> REPLAY: run again from an old checkpoint. Input None means "no new input".
  * update_state(old_config, {...}) -> FORK: change a value in the past, then continue from there.

Production use: "why did the agent do that yesterday?" Open its thread, find the step where the state went
wrong, fix the value, and re-run only from that point.

Warning: replaying RE-RUNS the nodes after that checkpoint. If one of them sends an email, it is sent again
(topic 06 shows how to protect yourself).

Read first:
  - Checkpointers (history, replay, fork): https://docs.langchain.com/oss/python/langgraph/checkpointers

Run:  python topics/02_state_history_and_time_travel.py
"""
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    price: int
    discount: int
    total: int


def pick_discount(state: State) -> dict:
    return {"discount": 90}  # the "bug": someone meant 10


def compute_total(state: State) -> dict:
    return {"total": state["price"] - state["price"] * state["discount"] // 100}


builder = StateGraph(State)
builder.add_node("pick_discount", pick_discount)
builder.add_node("compute_total", compute_total)
builder.add_edge(START, "pick_discount")
builder.add_edge("pick_discount", "compute_total")
builder.add_edge("compute_total", END)
graph = builder.compile(checkpointer=InMemorySaver())

if __name__ == "__main__":
    config = {"configurable": {"thread_id": "order-1"}}
    print("result with the bug:", graph.invoke({"price": 200}, config))

    print("\nhistory (newest first):")
    history = list(graph.get_state_history(config))
    for snap in history:
        print(f"  next={snap.next!s:22} values={snap.values}")

    # Find the moment just BEFORE compute_total ran.
    before_total = next(s for s in history if s.next == ("compute_total",))

    # Fork: same past, corrected discount. update_state returns the config of the NEW checkpoint.
    fixed = graph.update_state(before_total.config, {"discount": 10})
    print("\nafter the fix:", graph.invoke(None, fixed))  # only compute_total runs again

# BREAK IT: replace `fixed` with `before_total.config` in the last line. You replay the old checkpoint without
# the fix, so the wrong total (20) comes back.
