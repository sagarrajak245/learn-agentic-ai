"""
CHAPTER 3 PROJECT - A refund agent you can kill and bring back

  START -> load_order -> assess -> approval -> issue_refund -> notify -> END
                                      |
                                      +-- rejected --> notify

What each part shows:
  load_order ..... saves a plain checkpoint
  assess ......... LLM call. It must NOT be paid for again after a restart (topics 01 + 05)
  approval ....... interrupt() for refunds above LIMIT; small ones pass automatically (topics 03 + 04)
  issue_refund ... the dangerous side effect, protected by an idempotency key (topic 06)
  notify ......... tells the customer what happened

Every command below is a SEPARATE Python process. Nothing is shared except one SQLite file, so each command
is a real "the server restarted" test. Try this, from the level-1 folder:

  python chapters/03-persistence-and-human-in-the-loop/project/refund_agent.py start A-100
  python chapters/03-persistence-and-human-in-the-loop/project/refund_agent.py status A-100
  python chapters/03-persistence-and-human-in-the-loop/project/refund_agent.py approve A-100 --by priya --crash
  python chapters/03-persistence-and-human-in-the-loop/project/refund_agent.py status A-100
  python chapters/03-persistence-and-human-in-the-loop/project/refund_agent.py resume A-100

--crash kills the process right AFTER the money moved and BEFORE LangGraph could save that. That is the worst
possible moment. After `resume`, the log shows one LLM call and the ledger shows one payment.

Orders: A-100 (900, needs approval), A-200 (20, automatic). Also: reject A-100 --by priya --reason "...",
and `reset` to delete the demo database.

Not covered: --by is just text here. A real system must check who the reviewer is and whether they may
approve this amount (Chapter 12).
"""
import argparse
import operator
import os
import sqlite3
import sys
from pathlib import Path
from typing import Annotated, Literal, TypedDict

from dotenv import load_dotenv
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
load_dotenv(Path(__file__).resolve().parents[3] / ".env")

DB_PATH = Path(__file__).with_name("refunds.db")  # gitignored
LIMIT = 50  # refunds above this need a human
ORDERS = {
    "A-100": {"amount": 900, "reason": "Laptop arrived with a cracked screen."},
    "A-200": {"amount": 20, "reason": "Phone case was the wrong colour."},
}


def ask(prompt: str, fake: str) -> str:
    """Groq if a key is set, otherwise the canned `fake` text."""
    if not os.getenv("GROQ_API_KEY"):
        return fake
    from langchain_groq import ChatGroq

    llm = ChatGroq(model=os.getenv("LLM_MODEL", "openai/gpt-oss-120b"), temperature=0)
    return llm.invoke(prompt).content.strip()


# ---------------------------------------------------------------- the "payment provider"
def pay_refund(key: str, amount: int) -> str:
    """Pretend external service with its own table. PRIMARY KEY means one key can only ever pay once."""
    conn = sqlite3.connect(DB_PATH)
    try:
        with conn:  # commits on success
            conn.execute("CREATE TABLE IF NOT EXISTS ledger (key TEXT PRIMARY KEY, amount INTEGER)")
            added = conn.execute("INSERT OR IGNORE INTO ledger VALUES (?, ?)", (key, amount)).rowcount
    finally:
        conn.close()
    return "paid" if added else "already paid earlier, nothing sent"


def read_ledger() -> list[tuple]:
    conn = sqlite3.connect(DB_PATH)
    try:
        return conn.execute("SELECT key, amount FROM ledger").fetchall()
    except sqlite3.OperationalError:  # table does not exist yet: nothing was ever paid
        return []
    finally:
        conn.close()


# ---------------------------------------------------------------- STATE
class RefundState(TypedDict):
    order_id: str
    amount: int
    reason: str
    assessment: str
    approved: bool
    decided_by: str
    note: str
    message: str
    log: Annotated[list[str], operator.add]  # append-only: proves which steps ran, and how often


# ---------------------------------------------------------------- NODES
def load_order(state: RefundState) -> dict:
    order = ORDERS[state["order_id"]]
    return {"amount": order["amount"], "reason": order["reason"], "log": ["order loaded"]}


def assess(state: RefundState) -> dict:
    text = ask(
        f"A customer wants a refund of {state['amount']}. Reason: {state['reason']} "
        "In one sentence, tell the reviewer whether this looks reasonable.",
        "Looks reasonable: the item was not as ordered. (fake assessment)",
    )
    return {"assessment": text, "log": ["LLM assessment made"]}


def approval(state: RefundState) -> Command[Literal["issue_refund", "notify"]]:
    if state["amount"] <= LIMIT:
        return Command(
            update={"approved": True, "decided_by": "policy", "log": ["auto-approved (small amount)"]},
            goto="issue_refund",
        )
    # Everything above interrupt() runs again on resume, so there are no side effects up here.
    decision = interrupt(
        {"order": state["order_id"], "amount": state["amount"], "reason": state["reason"],
         "assessment": state["assessment"]}
    )
    approved = decision.get("approved") is True  # only an explicit True counts as a yes
    return Command(
        update={
            "approved": approved,
            "decided_by": decision["by"],
            "note": decision.get("note", ""),
            "log": [f"{'approved' if approved else 'rejected'} by {decision['by']}"],
        },
        goto="issue_refund" if approved else "notify",
    )


def issue_refund(state: RefundState) -> dict:
    # The key depends only on the order, so every retry of this refund sends the same key.
    result = pay_refund(f"refund:{state['order_id']}", state["amount"])
    if os.getenv("DEMO_CRASH"):
        print("!! process killed after paying, before the checkpoint was saved", flush=True)
        os._exit(1)  # dies instantly: no cleanup, no exception - like pulling the plug
    return {"log": [f"refund: {result}"]}


def notify(state: RefundState) -> dict:
    if state["approved"]:
        text = f"Your refund of {state['amount']} for {state['order_id']} is on its way."
    else:
        text = f"We could not refund {state['order_id']}. {state['note']}".strip()
    return {"message": text, "log": ["customer notified"]}


# ---------------------------------------------------------------- WIRING
builder = StateGraph(RefundState)
for node in (load_order, assess, approval, issue_refund, notify):
    builder.add_node(node.__name__, node)
builder.add_edge(START, "load_order")
builder.add_edge("load_order", "assess")
builder.add_edge("assess", "approval")
# no edge out of "approval": its Command(goto=...) decides
builder.add_edge("issue_refund", "notify")
builder.add_edge("notify", END)


# ---------------------------------------------------------------- COMMAND LINE
def show(snapshot) -> None:
    values = snapshot.values
    if snapshot.interrupts:
        print("WAITING for a human decision:")
        for key, value in snapshot.interrupts[0].value.items():
            print(f"   {key:10} {value}")
    elif snapshot.next:
        print(f"UNFINISHED: stopped before {snapshot.next[0]!r} completed. Use `resume`.")
    else:
        print("DONE:", values["message"])
    print("log   :", " -> ".join(values.get("log", [])))
    print("ledger:", read_ledger() or "no payments")


def main() -> None:
    parser = argparse.ArgumentParser(description="Refund agent that survives restarts")
    parser.add_argument("command", choices=["start", "status", "approve", "reject", "resume", "reset"])
    parser.add_argument("order_id", nargs="?", choices=sorted(ORDERS))
    parser.add_argument("--by", default="", help="reviewer name (needed for approve/reject)")
    parser.add_argument("--reason", default="", help="why it was rejected")
    parser.add_argument("--crash", action="store_true", help="kill the process right after paying")
    args = parser.parse_args()

    if args.command == "reset":
        for path in DB_PATH.parent.glob(DB_PATH.name + "*"):  # also the -wal and -shm helper files
            path.unlink()
        print("demo database deleted")
        return
    if not args.order_id:
        parser.error("order_id is required")
    if args.command in ("approve", "reject") and not args.by:
        parser.error("--by is required: every decision needs a name on it")
    if args.crash:
        os.environ["DEMO_CRASH"] = "1"

    with SqliteSaver.from_conn_string(str(DB_PATH)) as saver:
        graph = builder.compile(checkpointer=saver)
        config = {"configurable": {"thread_id": f"refund-{args.order_id}"}}
        before = graph.get_state(config)

        # Guards: each command is only allowed in the situation it is meant for.
        if args.command == "start" and before.values:
            sys.exit("This refund already exists. Use `status`, or `reset` to begin again.")
        if args.command != "start" and not before.values:
            sys.exit("Nothing found for this order. Use `start` first.")
        if args.command in ("approve", "reject") and not before.interrupts:
            sys.exit("This refund is not waiting for a decision.")
        if args.command == "resume" and (before.interrupts or not before.next):
            sys.exit("Nothing to resume: it is finished, or waiting for a human.")

        run_input = {
            "start": {"order_id": args.order_id, "log": []},
            "approve": Command(resume={"approved": True, "by": args.by}),
            "reject": Command(resume={"approved": False, "by": args.by, "note": args.reason}),
            "resume": None,  # None = continue from the last checkpoint
        }
        if args.command in run_input:
            # durability="sync": save each checkpoint BEFORE the next step starts. A bit slower than the
            # default ("async"), but a crash cannot lose a finished step. Worth it when money is involved.
            graph.invoke(run_input[args.command], config, durability="sync")
        show(graph.get_state(config))


if __name__ == "__main__":
    main()

# BREAK IT: in issue_refund, add os.getpid() to the key, then repeat the crash demo (after `reset`). The ledger
# shows two payments, because the resumed process builds a different key.
#
# EXTENSIONS: (1) add an "edit" decision that refunds a smaller amount; (2) remind the reviewer when a thread has
# waited more than a day; (3) swap SqliteSaver for PostgresSaver.
