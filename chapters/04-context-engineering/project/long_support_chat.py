"""
CHAPTER 4 PROJECT - A long support chat, with three ways to manage its context

One 12-turn support chat is played three times. Only the context strategy changes:

  full     send every message on every call                          (topic 02)
  window   send only the newest messages that fit                    (topic 03)
  managed  facts in state + summary + cleared tool results + window  (topics 01, 04, 05, 07)

At the end each version gets the same question. The answer needs three things from early in the chat:
  * the order number                       (turn 1)
  * the CURRENT address                    (turn 4, which replaced the one from turn 2)
  * where to leave the box if nobody is in (turn 3, only ever mentioned in passing)
Then we compare the tokens spent and the facts remembered.

        START -> add_turn --over the limit--> compact --> build_context --last turn--> answer --> END
                     |                                     ^     |
                     +-------------- under the limit ------+     +--other turns--> END

Design choices to notice:
  * FACTS (order id, address) are written by code into their own state key. They are exact, and a new value
    replaces the old one. The SUMMARY holds the softer things and is allowed to be a little vague.
  * Compaction has a high trigger and a low target. It runs rarely, so the prompt start stays stable (caching).
  * The cut is always at the start of a user turn, so a tool call never loses its result.
  * The summarizer's own tokens are counted as well. Managing context is not free.

The customer and the assistant are scripted, so all three versions see the same chat and a live run needs only
a few LLM calls: the summaries and the three final answers.

Run:  python project/long_support_chat.py            (fake replies if GROQ_API_KEY is empty, else Groq)
"""
import os
import sys
from pathlib import Path
from typing import Annotated, Literal, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import (
    AIMessage, AnyMessage, HumanMessage, RemoveMessage, SystemMessage, ToolMessage, trim_messages,
)
from langchain_core.messages.utils import count_tokens_approximately as tokens
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
load_dotenv(Path(__file__).resolve().parents[3] / ".env")

WINDOW_TOKENS = 500     # "window": the most history it may send
COMPACT_TRIGGER = 900   # "managed": compact when the stored history is larger than this...
KEEP_TURNS = 2          # ...and keep only this many user turns word for word

INSTRUCTIONS = "You are a support agent. Answer in one short sentence, using only this conversation. If something is missing, say so."
FINAL_QUESTION = "Please confirm: what is my order number, which address is it going to, and where should the driver leave it if I am out?"
EXPECTED = {"order": "A-731", "address": "9 Lake Road", "place": "4B"}


def ask(messages: list[AnyMessage], fake: str) -> str:
    """Groq if a key is set, otherwise the canned `fake` text."""
    if not os.getenv("GROQ_API_KEY"):
        return fake
    from langchain_groq import ChatGroq

    llm = ChatGroq(model=os.getenv("LLM_MODEL", "openai/gpt-oss-120b"), temperature=0)
    return llm.invoke(messages).content.strip()


# ---------------------------------------------------------------- THE SCRIPTED CHAT
def turn(user: str, reply: str, facts: dict | None = None, tool_result: str = "") -> dict:
    return {"user": user, "reply": reply, "facts": facts or {}, "tool_result": tool_result}


TRACKING_DUMP = "scan event: parcel moved between belts; " * 40  # a typical noisy tool result

CHAT = [
    turn("Hi, I have a question about order A-731.", "Sure, I have it open.", {"order": "A-731"}, TRACKING_DUMP),
    turn("Please send it to 12 Hill Street.", "Done, it goes to 12 Hill Street.", {"address": "12 Hill Street"}),
    turn("If I am out, the driver can leave it with my neighbour in flat 4B.", "Good to know, I will add a note."),
    turn("Wait, I moved! Use 9 Lake Road instead.", "Changed to 9 Lake Road.", {"address": "9 Lake Road"}),
    turn("Where is the parcel now?", "It is at the depot.", tool_result=TRACKING_DUMP),
    turn("Do you sell gift cards?", "Yes, from 10 to 200 euros."),
    turn("Do they expire?", "After three years."),
    turn("Any news about the parcel?", "It is on the truck.", tool_result=TRACKING_DUMP),
    turn("What are your opening hours?", "9 to 18, Monday to Friday."),
    turn("Can I pay by bank transfer?", "Yes, it takes two days to clear."),
    turn("Do you ship to Norway?", "Yes, within five days."),
    turn(FINAL_QUESTION, ""),
]


# ---------------------------------------------------------------- STATE
class ChatState(TypedDict):
    strategy: Literal["full", "window", "managed"]
    turn: dict                                        # the turn being played now
    messages: Annotated[list[AnyMessage], add_messages]
    facts: dict                                       # exact values, one current value per key
    summary: str
    context: list[AnyMessage]                         # what the model sees in this call
    input_tokens: int                                 # running total over the whole chat
    compactions: int
    answer: str


# ---------------------------------------------------------------- NODES
def add_turn(state: ChatState) -> dict:
    """Store the new user message. The facts are saved here by code; in a real app a tool would do it."""
    t = state["turn"]
    return {"messages": [HumanMessage(t["user"])], "facts": {**state["facts"], **t["facts"]}}


def needs_compaction(state: ChatState) -> Literal["compact", "build_context"]:
    if state["strategy"] == "managed" and tokens(state["messages"]) > COMPACT_TRIGGER:
        return "compact"
    return "build_context"


def compact(state: ChatState) -> dict:
    """Turn everything except the last KEEP_TURNS user turns into a summary, and delete it from the state."""
    starts = [i for i, m in enumerate(state["messages"]) if isinstance(m, HumanMessage)]
    old = state["messages"][: starts[-KEEP_TURNS]]     # the cut is at a user message: no tool call is split

    # Raw tool results are not worth summarizing: the assistant's reply already says what mattered.
    lines = [f"{m.type}: {m.content}" for m in old if m.content and not isinstance(m, ToolMessage)]
    prompt = [HumanMessage(
        "Update the summary of a support chat. Keep decisions, preferences, delivery instructions and open "
        "problems. Skip small talk. At most 60 words.\n\n"
        f"Current summary: {state['summary'] or '(none)'}\n\nNew messages:\n" + "\n".join(lines)
    )]
    # The offline stand-in keeps lines that mention the driver. It can only keep what is really there.
    fake = " ".join([state["summary"], *(ln for ln in lines if "driver" in ln)]).strip()
    return {
        "summary": ask(prompt, fake),
        "messages": [RemoveMessage(id=m.id) for m in old],
        "input_tokens": state["input_tokens"] + tokens(prompt),   # the summary call costs tokens too
        "compactions": state["compactions"] + 1,
    }


def build_context(state: ChatState) -> dict:
    """STATE -> CONTEXT. This function is the whole point of the chapter."""
    history = state["messages"]
    context: list[AnyMessage] = [SystemMessage(INSTRUCTIONS)]          # stable text first (caching)

    if state["strategy"] == "window":
        history = trim_messages(history, max_tokens=WINDOW_TOKENS, token_counter=tokens, strategy="last", start_on="human")

    if state["strategy"] == "managed":
        known = f"Known facts: {state['facts']}\nSummary of earlier messages: {state['summary'] or '(none)'}"
        context.append(SystemMessage(known))
        # Older turns' tool results were already used in a reply, so a short note is enough.
        history = [ToolMessage("[cleared, can be fetched again]", tool_call_id=m.tool_call_id)
                   if isinstance(m, ToolMessage) else m for m in history]

    context += history
    return {"context": context, "input_tokens": state["input_tokens"] + tokens(context)}


def is_last_turn(state: ChatState) -> Literal["answer", "__end__"]:
    return "answer" if state["turn"]["user"] == FINAL_QUESTION else END


def answer(state: ChatState) -> dict:
    # The offline stand-in can only repeat facts that are in its context, just like a real model.
    seen = str([m.content for m in state["context"]])
    fake = "I can see: " + (", ".join(v for v in EXPECTED.values() if v in seen) or "none of that")
    return {"answer": ask(state["context"], fake)}


# ---------------------------------------------------------------- WIRING
builder = StateGraph(ChatState)
builder.add_node("add_turn", add_turn)
builder.add_node("compact", compact)
builder.add_node("build_context", build_context)
builder.add_node("answer", answer)
builder.add_edge(START, "add_turn")
builder.add_conditional_edges("add_turn", needs_compaction)
builder.add_edge("compact", "build_context")
builder.add_conditional_edges("build_context", is_last_turn)
builder.add_edge("answer", END)
graph = builder.compile(checkpointer=InMemorySaver())   # chapter 3: one thread per chat


def scripted_reply(n: int, t: dict) -> list[AnyMessage]:
    """What the assistant did in this turn: maybe a tool call with its result, then the reply."""
    messages: list[AnyMessage] = []
    if t["tool_result"]:
        messages += [AIMessage("", tool_calls=[{"name": "track_parcel", "args": {}, "id": f"call_{n}"}]),
                     ToolMessage(t["tool_result"], tool_call_id=f"call_{n}")]
    return messages + [AIMessage(t["reply"])]


def play(strategy: str) -> dict:
    config = {"configurable": {"thread_id": strategy}}
    graph.update_state(config, {"strategy": strategy, "messages": [], "facts": {}, "summary": "",
                                "input_tokens": 0, "compactions": 0, "answer": ""})
    for n, t in enumerate(CHAT):
        state = graph.invoke({"turn": t}, config)
        if t["reply"]:
            graph.update_state(config, {"messages": scripted_reply(n, t)})
    return state


if __name__ == "__main__":
    results = {s: play(s) for s in ("full", "window", "managed")}

    print(f"{'strategy':9} {'total input':>12} {'last call':>10} {'compactions':>12}  facts remembered")
    for name, r in results.items():
        answer_text = r["answer"].replace("\u202f", " ").replace("\u00a0", " ").replace("\u2011", "-")  # fancy spaces/dashes
        found = [k for k, v in EXPECTED.items() if v.lower() in answer_text.lower()]
        print(f"{name:9} {r['input_tokens']:12,} {tokens(r['context']):10,} {r['compactions']:12}  {len(found)}/3 {found}")

    for name, r in results.items():
        print(f"\n{name}: {r['answer']}")
    print("\nmanaged state:\n  facts  :", results["managed"]["facts"], "\n  summary:", results["managed"]["summary"])

# BREAK IT: in build_context, replace {state['summary'] or '(none)'} with (none). The order and the address survive,
# because they are facts in the state. The neighbour's flat is lost: only the summary knew about it.

# EXTENSIONS: (1) add a token budget (topic 06) to build_context; (2) save cleared tool results and give the
# agent a tool to load them (topic 04); (3) keep facts and summary for the customer's NEXT chat (Chapter 5).
