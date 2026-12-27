"""
FUNDAMENTALS - Approval gate (a human decides before a sensitive action)

The most useful human-in-the-loop pattern. The agent PREPARES an action, a person REVIEWS it, and only then
does code run it. A good gate offers three answers, not two:
  approve -> run it as proposed
  edit    -> run it with the reviewer's changes
  reject  -> do not run it, and record why

Design rules:
  * Show the reviewer the exact thing that will happen (recipient, text, amount), not "Continue?".
  * Keep the gate and the action in SEPARATE nodes. The gate node re-runs on resume; the action must not.
  * Default to "no": an unknown answer is treated as a rejection.
  * Gate only what matters. If people approve 100 things a day, they stop reading.

Read first:
  - Interrupts (approve or reject): https://docs.langchain.com/oss/python/langgraph/interrupts
  - Microsoft, agents that wait for humans: https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/building-ai-agents-that-wait-for-humans/4496310

Run:  python topics/04_approval_gate.py
"""
from typing import Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class State(TypedDict):
    to: str
    body: str
    outcome: str


def draft_email(state: State) -> dict:
    return {"body": "Your account will be closed on Friday."}


def review(state: State) -> Command[Literal["send_email", "__end__"]]:
    decision = interrupt({"action": "send_email", "to": state["to"], "body": state["body"]})
    if decision.get("type") == "approve":
        return Command(goto="send_email")
    if decision.get("type") == "edit":
        return Command(update={"body": decision["body"]}, goto="send_email")
    # "reject" AND anything we do not recognise end up here: the safe default is to do nothing.
    return Command(update={"outcome": f"not sent: {decision.get('reason', 'no reason given')}"}, goto=END)


def send_email(state: State) -> dict:
    return {"outcome": f"SENT to {state['to']}: {state['body']}"}  # pretend side effect


builder = StateGraph(State)
builder.add_node("draft_email", draft_email)
builder.add_node("review", review)
builder.add_node("send_email", send_email)
builder.add_edge(START, "draft_email")
builder.add_edge("draft_email", "review")
builder.add_edge("send_email", END)
graph = builder.compile(checkpointer=InMemorySaver())

if __name__ == "__main__":
    decisions = [
        {"type": "approve"},
        {"type": "edit", "body": "Your trial ends on Friday. Want to keep your account?"},
        {"type": "reject", "reason": "wrong customer"},
        {"type": "banana"},  # nonsense must never mean yes
    ]
    for i, decision in enumerate(decisions):
        config = {"configurable": {"thread_id": f"email-{i}"}}
        graph.invoke({"to": "sam@example.com", "body": "", "outcome": ""}, config)  # runs until the gate
        final = graph.invoke(Command(resume=decision), config)
        print(f"{decision['type']:8} -> {final['outcome']}")

# BREAK IT: turn the logic around - `if type == "reject": stop, else: send`. Now "banana" sends the email.
# Always list what is allowed, never what is forbidden.
