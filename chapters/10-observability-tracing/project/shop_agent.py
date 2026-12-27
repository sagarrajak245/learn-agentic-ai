"""
CHAPTER 10 PROJECT, part 2 - A LangGraph agent with a tracer, and with bugs

Without arguments, a scripted model plays 4 runs. Three of them contain a typical bug. Do not look for the bugs in this
file. Look at the answers first, and then find the reasons with trace_viewer.py.

The agent itself has no tracing code. The tracer is given once in the config, and LangGraph reports every step to it.
If LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY are in .env, the same runs are also sent to Langfuse.

Run:
  python project/shop_agent.py                                   4 scripted runs (no key needed)
  python project/shop_agent.py --ask "Where is order A-300?"     one real run on Groq (about 2 LLM calls)
"""
import argparse
import os
import sys
from pathlib import Path
from typing import Annotated, TypedDict

from dotenv import load_dotenv
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.tools import tool
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from tracer import FileTracer

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
load_dotenv(Path(__file__).resolve().parents[3] / ".env")

MAX_MODEL_CALLS = 5
VERSION = "2.4.0"
PROMPT = ("You are the assistant of a snack shop. Answer in one or two sentences, using only tool results. "
          "If a tool reports an error, say honestly that you cannot find it out.")


class State(TypedDict):
    messages: Annotated[list, add_messages]


@tool
def get_order(order_id: str) -> str:
    """Get status and delivery day of one order."""
    if order_id == "A-500":
        return "ERROR database does not answer"
    return {"A-100": "delayed, arrives Friday", "A-300": "delivered on Monday"}.get(order_id, "ERROR")


@tool
def search_docs(query: str) -> str:
    """Search the help pages: delivery, returns, orders."""
    return "Orders are normally delivered within 2 to 5 days."


TOOLS = {t.name: t for t in (get_order, search_docs)}


class ScriptedModel(BaseChatModel):
    """Plays a fixed role for each question. It reports like a real model, so the tracer sees no difference."""

    @property
    def _llm_type(self) -> str:
        return "scripted"

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        question = next(m.content for m in messages if isinstance(m, HumanMessage))
        last = messages[-1]
        text, call = "", None
        if "A 100" in question:
            call = ("get_order", {"order_id": "A 100"})
        elif isinstance(last, HumanMessage):
            call = ("search_docs", {"query": "order"}) if "A-300" in question else \
                ("get_order", {"order_id": "A-500" if "A-500" in question else "A-100"})
        else:
            text = "Your order arrives on Friday." if "A-500" in question else last.content
        calls = [{"name": call[0], "args": call[1], "id": f"c{len(messages)}"}] if call else []
        size = sum(len(m.content) for m in messages) // 4
        usage = {"input_tokens": size, "output_tokens": 20, "total_tokens": size + 20}
        message = AIMessage(text, tool_calls=calls, usage_metadata=usage,
                            response_metadata={"model_name": "scripted", "finish_reason": "stop"})
        return ChatResult(generations=[ChatGeneration(message=message)])


def build(llm):
    def ask_model(state: State) -> dict:
        if sum(isinstance(m, AIMessage) for m in state["messages"]) >= MAX_MODEL_CALLS:
            return {"messages": [AIMessage("I could not solve this. A colleague will answer you.")]}
        return {"messages": [llm.invoke([SystemMessage(PROMPT), *state["messages"]])]}

    def run_tools(state: State) -> dict:
        results = []
        for call in state["messages"][-1].tool_calls:
            chosen = TOOLS.get(call["name"])
            results.append(chosen.invoke(call) if chosen else
                           ToolMessage("ERROR this tool does not exist", tool_call_id=call["id"]))
        return {"messages": results}

    def next_step(state: State) -> str:
        return "run_tools" if state["messages"][-1].tool_calls else END

    graph = StateGraph(State)
    graph.add_node("ask_model", ask_model)
    graph.add_node("run_tools", run_tools)
    graph.add_edge(START, "ask_model")
    graph.add_conditional_edges("ask_model", next_step, ["run_tools", END])
    graph.add_edge("run_tools", "ask_model")
    return graph.compile()


def handlers() -> list:
    found = [FileTracer()]
    if os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"):
        from langfuse import Langfuse
        from langfuse.langchain import CallbackHandler

        from tracer import safe_text

        def mask(*, data, **_):
            return safe_text(data)

        Langfuse(mask=mask)
        found.append(CallbackHandler())
    return found


def answer(app, callbacks: list, question: str, user: str, tenant: str, session: str) -> str:
    config = {
        "callbacks": callbacks, "run_name": "shop-agent",
        "metadata": {"user": user, "tenant": tenant, "session": session, "version": VERSION,
                     "langfuse_user_id": user, "langfuse_session_id": session}}
    try:
        return app.invoke({"messages": [HumanMessage(question)]}, config)["messages"][-1].content
    except Exception:  # model API down, rate limit. The reason is in the trace
        return "Sorry, something went wrong. Please try again later."


def main() -> None:
    parser = argparse.ArgumentParser(description="Shop agent with a tracer")
    parser.add_argument("--ask", metavar="QUESTION", help="one real run on Groq")
    args = parser.parse_args()
    if args.ask is not None:
        if not os.getenv("GROQ_API_KEY"):
            parser.error("--ask needs GROQ_API_KEY in .env")
        from langchain_groq import ChatGroq

        llm = ChatGroq(model=os.getenv("LLM_MODEL", "openai/gpt-oss-120b"), temperature=0)
        runs = [(args.ask, "u-1", "acme", "chat-9")]
        app = build(llm.bind_tools(list(TOOLS.values())))
    else:
        app = build(ScriptedModel())
        runs = [("Where is order A-100? My mail is priya@example.com", "u-1", "acme", "chat-1"),
                ("Where is order A-300?", "u-1", "acme", "chat-1"),
                ("Where is order A-500?", "u-2", "acme", "chat-2"),
                ("Where is order A 100?", "u-3", "globex", "chat-3")]
    callbacks = handlers()
    for question, user, tenant, session in runs:
        print(f"{user}: {question}\n   agent: {answer(app, callbacks, question, user, tenant, session)}")
    if len(callbacks) > 1:
        from langfuse import get_client

        get_client().flush()  # sent in the background: without this line the last steps are lost
    print("\nNow run trace_viewer.py")


if __name__ == "__main__":
    main()

# BREAK IT: repair the infinite loop without touching the model. In get_order, return a helpful error for unknown ids:
# "ERROR unknown id. The format is A-100, with a dash". Then run with --ask "Where is order A 100?" and compare the
# traces. (The scripted model cannot learn from the text, a real one often can.)
