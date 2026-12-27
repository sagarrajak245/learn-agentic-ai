"""
FUNDAMENTALS - Side effects on resume (how agents charge a card twice)

Checkpoints are saved BETWEEN nodes, never in the middle of one. So picture this node:
        charge_card()     <- the money moved
        <crash>           <- the server dies before the node returns
On resume LangGraph has no record that this node finished, so it runs again and the customer pays twice.
The checkpointer cannot fix this: it only knows about state, not about the outside world.

The fix is IDEMPOTENCY: doing it twice has the same effect as doing it once. Send a unique key with the
request, and let the RECEIVER ignore a key it has already seen. Many payment APIs support such keys.

Rules for the key:
  * the same for every retry of the same action  -> build it from stable data (thread id, order id)
  * never random or time-based inside the node   -> a new key on each retry protects nothing

Read first:
  - Interrupts (side effects before a pause must be idempotent): https://docs.langchain.com/oss/python/langgraph/interrupts
  - Augment Code, async agent workflows: https://www.augmentcode.com/guides/async-ai-agent-workflows

Run:  python topics/06_side_effects_and_idempotency.py
"""
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph


class FakeBank:
    """Stands in for a payment provider. It lives outside the graph, like the real world."""

    def __init__(self) -> None:
        self.charges: list[int] = []
        self.seen: set[str] = set()

    def charge(self, amount: int, key: str | None = None) -> None:
        if key is not None:
            if key in self.seen:
                return  # already done: report success, move no money
            self.seen.add(key)
        self.charges.append(amount)


class State(TypedDict):
    order_id: str
    paid: bool


def run_with_crash(use_key: bool) -> list[int]:
    bank = FakeBank()
    crash = {"pending": True}

    def pay(state: State) -> dict:
        key = f"charge:{state['order_id']}" if use_key else None  # stable: the same on every retry
        bank.charge(100, key)
        if crash["pending"]:
            crash["pending"] = False
            raise RuntimeError("server died after charging, before saving")
        return {"paid": True}

    builder = StateGraph(State)
    builder.add_node("pay", pay)
    builder.add_edge(START, "pay")
    builder.add_edge("pay", END)
    graph = builder.compile(checkpointer=InMemorySaver())
    config = {"configurable": {"thread_id": "checkout-1"}}
    try:
        graph.invoke({"order_id": "A-1", "paid": False}, config)
    except RuntimeError:
        pass
    graph.invoke(None, config)  # resume: the whole pay node runs again
    return bank.charges


if __name__ == "__main__":
    print("without a key:", run_with_crash(use_key=False))  # charged twice
    print("with a key   :", run_with_crash(use_key=True))   # charged once

# BREAK IT: build the key with uuid.uuid4() inside pay(). The customer is charged twice again: every retry
# looks like a brand-new payment.
