"""
CHAPTER 1 PROJECT - Support-ticket triage graph

Ties together everything from topics/ 01-06:
  state + nodes ........ one shared TicketState
  conditional routing .. route a ticket to billing / tech / general
  reducers ............. `history` keeps a log of everything that happened (append-only)
  a cycle .............. draft -> check -> (not good? redo with feedback) -> ... capped at 3 attempts
  LLM in nodes ......... classification + drafting (fake replies if GROQ_API_KEY is not set)

Flow:
   START -> classify -> (router) -> draft_billing | draft_tech | draft_general
                                         ^                |
                                         |                v
                                         +--- (fail) quality_check --(pass or 3 tries)--> END

The "quality rule" is deliberately simple and deterministic: a reply must mention the ticket id.
The first draft is written WITHOUT being told that, so it usually fails once and you can watch the loop fix it.

Read first:
  - https://docs.langchain.com/oss/python/langgraph/graph-api-control-flow
  - https://www.anthropic.com/engineering/building-effective-agents  (routing + evaluator-optimizer ideas)

Run:  python project/ticket_triage.py
"""
import operator
import os
import sys
from pathlib import Path
from typing import Annotated, Literal, TypedDict

from dotenv import load_dotenv
from langgraph.graph import END, START, StateGraph

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
load_dotenv(Path(__file__).resolve().parents[3] / ".env")

MAX_ATTEMPTS = 3
CATEGORIES = ("billing", "tech", "general")


# ---------------------------------------------------------------- LLM helper (live or fake)
def ask(prompt: str, fake: str) -> str:
    """Call Groq if a key exists, otherwise return the canned `fake` text."""
    if not os.getenv("GROQ_API_KEY"):
        return fake
    from langchain_groq import ChatGroq

    llm = ChatGroq(model=os.getenv("LLM_MODEL", "openai/gpt-oss-120b"), temperature=0)
    return llm.invoke(prompt).content.strip()


# ---------------------------------------------------------------- 1) STATE
class TicketState(TypedDict):
    ticket_id: str
    message: str
    category: str
    reply: str
    feedback: str                               # what the checker wants fixed (empty on first try)
    attempts: int
    history: Annotated[list[str], operator.add]  # reducer -> append-only log


# ---------------------------------------------------------------- 2) NODES
def classify(state: TicketState) -> dict:
    # Fake fallback uses a keyword rule so the demo works offline.
    fake = "billing" if "charge" in state["message"].lower() else "tech"
    raw = ask(
        f"Classify this support ticket as exactly one word from {CATEGORIES}.\n"
        f"Ticket: {state['message']}",
        fake,
    ).lower()
    # LLM output is free text -> NORMALISE it before using it for routing. Unknown -> "general".
    category = next((c for c in CATEGORIES if c in raw), "general")
    return {"category": category, "history": [f"classified as {category}"]}


def route(state: TicketState) -> Literal["draft_billing", "draft_tech", "draft_general"]:
    # Plain function, no LLM: just maps the category to a node name.
    return {"billing": "draft_billing", "tech": "draft_tech"}.get(state["category"], "draft_general")


def _draft(state: TicketState, team: str) -> dict:
    # Shared by all three drafting nodes; only the "team" voice differs.
    note = f" Fix this problem first: {state['feedback']}" if state["feedback"] else ""
    prompt = (
        f"You are the {team} support team. Write a 2-sentence reply to: {state['message']}.{note}"
    )
    fake = f"Thanks for reaching out, the {team} team is on it."
    if state["feedback"]:  # fake model "obeys" the feedback so the loop can finish offline
        fake += f" Your ticket id is {state['ticket_id']}."
    reply = ask(prompt, fake)
    n = state["attempts"] + 1
    return {"reply": reply, "attempts": n, "history": [f"{team} draft #{n}"]}


def draft_billing(state: TicketState) -> dict:
    return _draft(state, "billing")


def draft_tech(state: TicketState) -> dict:
    return _draft(state, "technical")


def draft_general(state: TicketState) -> dict:
    return _draft(state, "general")


def quality_check(state: TicketState) -> dict:
    # The "evaluator". Deterministic rule: the reply must contain the ticket id.
    if state["ticket_id"] in state["reply"]:
        return {"feedback": "", "history": ["quality check: PASS"]}
    return {
        "feedback": f"Mention the ticket id {state['ticket_id']} in the reply.",
        "history": ["quality check: FAIL"],
    }


def after_check(state: TicketState) -> str:
    # Loop exit rules: (1) passed -> end. (2) out of attempts -> end anyway (never loop forever).
    if not state["feedback"] or state["attempts"] >= MAX_ATTEMPTS:
        return END
    return state["category"] if state["category"] in ("billing", "tech") else "general"


# ---------------------------------------------------------------- 3) WIRING
builder = StateGraph(TicketState)
builder.add_node("classify", classify)
builder.add_node("draft_billing", draft_billing)
builder.add_node("draft_tech", draft_tech)
builder.add_node("draft_general", draft_general)
builder.add_node("quality_check", quality_check)

builder.add_edge(START, "classify")
builder.add_conditional_edges("classify", route)
for drafter in ("draft_billing", "draft_tech", "draft_general"):
    builder.add_edge(drafter, "quality_check")
# After the check: either finish or loop back to the right drafter.
builder.add_conditional_edges(
    "quality_check",
    after_check,
    {"billing": "draft_billing", "tech": "draft_tech", "general": "draft_general", END: END},
)
graph = builder.compile()


if __name__ == "__main__":
    ticket = {
        "ticket_id": "T-1042",
        "message": "I was charged twice for my subscription this month.",
        "category": "",
        "reply": "",
        "feedback": "",
        "attempts": 0,
        "history": [],
    }
    print("--- live stream (one line per node) ---")
    final = ticket
    # Two stream modes at once: "updates" = what each node returned, "values" = full state so far.
    # The last "values" chunk IS the final state, so we never run the graph (and bill the LLM) twice.
    for mode, chunk in graph.stream(ticket, stream_mode=["updates", "values"]):
        if mode == "updates":
            node, change = next(iter(chunk.items()))
            print(f"[{node}] {change}")
        else:
            final = chunk
    print("\n--- final ---")
    print("reply   :", final["reply"])
    print("attempts:", final["attempts"])
    print("history :", final["history"])

# EXTENSIONS (try these): (1) replace the quality rule with an LLM judge; (2) add a "human_review" node when
# attempts hit MAX_ATTEMPTS without passing (Chapter 3 will do this properly with interrupts).
