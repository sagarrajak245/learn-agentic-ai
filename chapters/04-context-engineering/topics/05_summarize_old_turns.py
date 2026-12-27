"""
FUNDAMENTALS - Compaction: summarize the old turns, keep the recent ones

Trimming forgets. Compaction replaces the old messages with a short summary written by an LLM, and keeps the
last few messages word for word. Same goal, but the meaning survives.

Four things decide whether it works:
  * TRIGGER  - start only when the history is over a limit. Do not summarize on every turn.
  * KEEP     - the latest messages stay exact, because the user is still talking about them.
  * PROMPT   - say what must survive: names, ids, decisions, open problems. "Summarize this" loses them.
  * UPDATE   - give the old summary to the model and ask for a new one. Then there is always one summary.
A summary is lossy, and an error in it is repeated for the rest of the chat. Values that must be exact (order
id, address, amount) belong in their own state keys, not in a summary.

RemoveMessage tells the add_messages reducer to DELETE a message from the state. If you need the full chat for
audit or for the user to scroll through, store it separately first.

Ready-made version: SummarizationMiddleware in the `langchain` package. Build it once by hand to understand it.

Read first:
  - LangChain short-term memory (delete, summarize): https://docs.langchain.com/oss/python/langchain/short-term-memory
  - Microsoft Agent Framework, compaction strategies: https://learn.microsoft.com/agent-framework/agents/conversations/compaction

Run:  python topics/05_summarize_old_turns.py
"""
from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, RemoveMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from _common import get_llm_reply, tokens

TRIGGER = 120  # tokens. Tiny on purpose; real apps often start at a large share of the window
KEEP = 2       # the newest messages that stay word for word (with tool calls, cut at a user message instead: see the project)


class State(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    summary: str


def needs_compaction(state: State) -> str:
    return "compact" if tokens(state["messages"]) > TRIGGER else END


def compact(state: State) -> dict:
    old = state["messages"][:-KEEP]
    text = "\n".join(f"{m.type}: {m.content}" for m in old)
    summary = get_llm_reply(
        "Update the summary of a support chat. Keep every name, id, number, decision and open problem. "
        f"At most 50 words, no headings.\n\nCurrent summary: {state['summary'] or '(none)'}\n\nNew messages:\n{text}",
        fake="Priya (allergic to nuts) reported order A-100 as late. Agreed: free express shipping.",
    )
    # Two updates in one step: store the new summary, delete the messages it covers.
    return {"summary": summary, "messages": [RemoveMessage(id=m.id) for m in old]}


builder = StateGraph(State)
builder.add_node("compact", compact)
builder.add_conditional_edges(START, needs_compaction, ["compact", END])
builder.add_edge("compact", END)
graph = builder.compile()

chat = [
    HumanMessage("Hi, I am Priya. I am allergic to nuts, please remember that for my snack box."),
    AIMessage("Hello Priya! I have noted the nut allergy for your snack box."),
    HumanMessage("My order A-100 was due on Monday and it still has not arrived. I am quite annoyed."),
    AIMessage("I am sorry about that. A-100 is stuck at the depot. I can offer free express shipping."),
    HumanMessage("OK, please do the express shipping then."),
    AIMessage("Done. It will arrive tomorrow."),
    HumanMessage("Great. And can I add a second box?"),
]

if __name__ == "__main__":
    print("before:", len(chat), "messages,", tokens(chat), "tokens")
    result = graph.invoke({"messages": chat, "summary": ""})
    print("after :", len(result["messages"]), "messages,", tokens(result["messages"]), "tokens, plus the summary")
    print("summary:", result["summary"])
    print("kept   :", [m.content for m in result["messages"]])

    short = graph.invoke({"messages": chat[:2], "summary": ""})
    print("short chat is left alone:", len(short["messages"]), "messages, summary =", repr(short["summary"]))

# BREAK IT: return only {"summary": summary} from compact(). The summary is written, but nothing is deleted: all
# 7 messages are still there. You pay for the summary call and send more than before.
