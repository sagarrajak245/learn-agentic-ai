"""
FUNDAMENTALS - Three shapes for 2 or 3 agents

  PIPELINE    A -> B -> C          fixed order. Easiest to test. Use it when the steps are always the same.
  SUBAGENTS   lead calls A or B    like tools. They report back to the lead, and only the lead talks to the user.
              (supervisor)         Use it when the work differs per request. (Chapter 2 shows the loop version.)
  HANDOFF     A gives the user     control moves, and STAYS moved: the next user message goes directly to B.
              to B                 Use it for conversations, like being connected to another department.

The question that separates them: who speaks to the user, and who decides what happens next?

In LangGraph a handoff is a state key that says which agent is active, saved by the checkpointer between messages.

Read first:
  - LangChain, multi-agent patterns: https://docs.langchain.com/oss/python/langchain/multi-agent

Run:  python topics/02_three_team_shapes.py
"""
from typing import Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

import _common  # noqa: F401


# --- 1. PIPELINE: every agent gets the result of the one before
def extract(text: str) -> str:
    return text.upper()


def translate(text: str) -> str:
    return f"[translated] {text}"


def pipeline(text: str) -> str:
    return translate(extract(text))  # no decisions, so no lead is needed


# --- 2. SUBAGENTS: the lead picks helpers, and writes the only answer the user sees
SUBAGENTS = {
    "billing": lambda task: "invoice 7 is paid",
    "shipping": lambda task: "parcel arrives Friday",
}


def lead(question: str) -> str:
    chosen = [name for name in SUBAGENTS if name in question]  # an LLM would choose through tool calls
    reports = [SUBAGENTS[name](question) for name in chosen]
    return f"lead: {' and '.join(reports) or 'I can answer this myself.'}"


# --- 3. HANDOFF: the active agent is part of the state
class State(TypedDict, total=False):
    active: Literal["frontdesk", "technician"]
    message: str
    reply: str


def route(state: State) -> str:
    return state.get("active", "frontdesk")  # continue with whoever had the conversation last


def frontdesk(state: State) -> Command:
    if "broken" in state["message"]:
        # goto sends THIS message on, `active` makes sure the next message goes there too
        return Command(goto="technician", update={"active": "technician"})
    return Command(goto=END, update={"reply": "frontdesk: how can I help?"})


def technician(state: State) -> Command:
    if "thanks" in state["message"]:
        return Command(goto=END, update={"active": "frontdesk", "reply": "technician: bye, back to the front desk"})
    return Command(goto=END, update={"reply": f"technician: about '{state['message']}', did you restart it?"})


builder = StateGraph(State)
builder.add_node("frontdesk", frontdesk, destinations=("technician", END))
builder.add_node("technician", technician, destinations=(END,))
builder.add_conditional_edges(START, route, ["frontdesk", "technician"])
handoff = builder.compile(checkpointer=InMemorySaver())

if __name__ == "__main__":
    print("PIPELINE :", pipeline("hello"))
    print("SUBAGENTS:", lead("a question about billing and shipping"))
    print("HANDOFF")
    for message in ("hi", "my printer is broken", "yes, I did", "ok thanks", "hi again"):
        result = handoff.invoke({"message": message}, {"configurable": {"thread_id": "1"}})
        print(f"   user: {message:22} -> {result['reply']}")

# BREAK IT: remove update={"active": "technician"} from frontdesk. The first handoff still works, but "yes, I did" lands
# at the front desk again, which knows nothing about a printer. This is the classic handoff bug.
