"""
CHAPTER 6 PROJECT, part 2 - An agent that uses the shop server through MCP

        START -> model --tool calls--> tools --+
                   ^    \\--text--> END        |
                   +--------------------------+

The server decides what the user MAY do. This side, the host, decides what the MODEL may do for the user:

  1. ALLOWED    only tools that a developer has looked at. The server also offers `export_customers`, and it is ignored.
  2. APPROVAL   everything that is not on our own NO_APPROVAL list needs a yes from a person. The server's hints
                are not used for this, because a server can claim anything.
  3. TIMEOUT    a slow server cannot block the agent. After a timeout of a write we say "not known", never "failed".
  4. ERRORS     go back to the model as text, so it can correct itself or explain the problem.
  5. LIMITS     a maximum number of steps, and a maximum length for a result.
  6. RECEIPT    this code, not the model, lists the changes that really happened. A model can claim "refund done"
                without calling any tool, so never let its text be the only proof.

--user and --role stand in for a real login. The model never sees them as something it can choose.

Run:
  python project/agent.py                                                   the demo: six requests
  python project/agent.py --user priya --role customer "Where is A-100?"
  python project/agent.py --user sam --role support "Refund 40 euros for order A-100"     (asks you to approve)

Scripted model if GROQ_API_KEY is empty, else Groq.
"""
import argparse
import asyncio
import os
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Annotated, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from mcp import Client, MCPError, StdioServerParameters

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
load_dotenv(Path(__file__).resolve().parents[3] / ".env")

READ_ONLY = {"list_orders", "get_order"}   # our own list, not the server's hints
NO_APPROVAL = READ_ONLY | {"request_refund"}   # it only leaves a note for a colleague
ALLOWED = NO_APPROVAL | {"refund_order"}
MAX_STEPS = 6
MAX_RESULT = 2000   # characters
TIMEOUT = 10        # seconds per tool call

SYSTEM = SystemMessage(
    "You are the assistant of a snack shop. Answer in one or two short sentences, using only tool results. "
    "Prices are in euros. Say that something was done ONLY if a tool result in this conversation says so. "
    "If you have no tool for a request, say that you cannot do it."
)


Approve = Callable[[str, dict], bool]  # gets the tool name and arguments, returns yes or no


class State(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]


def scripted_model(messages: list[AnyMessage], tool_names: set[str]) -> AIMessage:
    """Offline stand-in for the LLM: picks one tool with simple rules, then repeats its result."""
    if isinstance(messages[-1], ToolMessage):
        return AIMessage(f"(scripted) {messages[-1].content}")
    text = messages[-1].content
    order = re.search(r"[A-Z]-\d+", text)
    amount = re.search(r"\b(\d+) euro", text)
    if "refund" in text.lower() and order and amount:
        name = "refund_order" if "refund_order" in tool_names else "request_refund"
        args = {"order_id": order[0], "amount": float(amount[1])}
    elif "cancel" in text.lower():
        name, args = "cancel_order", {}  # does not exist, see below
    elif order:
        name, args = "get_order", {"order_id": order[0]}
    else:
        name, args = "list_orders", {}
    if name not in tool_names:
        return AIMessage(f"(scripted) I have no tool for this ({name}).")
    return AIMessage("", tool_calls=[{"name": name, "args": args, "id": "call_1"}])


def make_model(tools: list) -> Callable:
    """`tools` are MCP tools. MCP and the LLM both use JSON Schema, so the translation is short."""
    if not os.getenv("GROQ_API_KEY"):
        names = {t.name for t in tools}
        return lambda messages: scripted_model(messages, names)
    from langchain_groq import ChatGroq

    llm = ChatGroq(model=os.getenv("LLM_MODEL", "openai/gpt-oss-120b"), temperature=0)
    return llm.bind_tools([
        {"type": "function", "function": {"name": t.name, "description": t.description, "parameters": t.input_schema}}
        for t in tools
    ]).invoke


async def run_tool(client: Client, call: dict, approve: Approve, receipt: list[str]) -> str:
    """Every tool call goes through here. The answer is always text for the model."""
    name, args = call["name"], call["args"]
    if name not in ALLOWED:  # the model can invent a name, or remember one from somewhere
        return f"ERROR there is no tool '{name}'."
    if name not in NO_APPROVAL and not approve(name, args):
        return "DECLINED by the person who has to approve this. Do not try again."
    try:
        result = await client.call_tool(name, args, read_timeout_seconds=TIMEOUT)
    except MCPError as e:  # timeouts and lost connections. The tool's own errors arrive in `result`
        print(f"   ! {type(e).__name__}: {e}")
        if name in READ_ONLY:
            return "ERROR the shop system did not answer."
        receipt.append(f"{name}({args}) -> UNKNOWN, a person must check")
        return "UNKNOWN if this was done. Do not repeat it. Tell the user that a person will check."
    text = "\n".join(c.text for c in result.content if c.type == "text")
    if len(text) > MAX_RESULT:
        text = text[:MAX_RESULT] + "... (cut)"
    if name not in READ_ONLY and not result.is_error:
        receipt.append(f"{name}({args})")
    return f"ERROR {text}" if result.is_error else text


async def answer(question: str, user: str, role: str, approve: Approve) -> tuple[str, list[str]]:
    """Returns the model's text, and the changes that really happened."""
    receipt: list[str] = []
    # The server gets the identity and a few basic variables of the system. Our API keys are not passed on.
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(Path(__file__).with_name("shop_server.py"))],
        env={"SHOP_USER": user, "SHOP_ROLE": role},
    )
    async with Client(params, read_timeout_seconds=30) as client:
        offered = (await client.list_tools()).tools
        tools = [t for t in offered if t.name in ALLOWED]
        print(f"   tools: {[t.name for t in tools]} (ignored: {[t.name for t in offered if t.name not in ALLOWED]})")
        model = make_model(tools)

        def model_node(state: State) -> dict:
            steps = sum(isinstance(m, AIMessage) for m in state["messages"])
            if steps >= MAX_STEPS:
                return {"messages": [AIMessage("I could not finish this. A person will help you.")]}
            try:
                return {"messages": [model([SYSTEM, *state["messages"]])]}
            except Exception as e:  # rate limit, network, provider down: end politely, and the receipt stays correct
                print(f"   ! the model call failed: {type(e).__name__}")
                return {"messages": [AIMessage("The assistant is not available right now. Please try again later.")]}

        async def tools_node(state: State) -> dict:
            results = []
            for call in state["messages"][-1].tool_calls:  # one after the other: writes should not race
                text = await run_tool(client, call, approve, receipt)
                print(f"   {call['name']}({call['args']}) -> {text}")
                results.append(ToolMessage(text, tool_call_id=call["id"]))
            return {"messages": results}

        def next_step(state: State) -> str:
            return "tools" if state["messages"][-1].tool_calls else END

        builder = StateGraph(State)
        builder.add_node("model", model_node)
        builder.add_node("tools", tools_node)
        builder.add_edge(START, "model")
        builder.add_conditional_edges("model", next_step, ["tools", END])
        builder.add_edge("tools", "model")
        final = await builder.compile().ainvoke({"messages": [HumanMessage(question)]})
        return final["messages"][-1].content, receipt


def ask_person(name: str, args: dict) -> bool:
    try:
        return input(f"   APPROVE {name}({args})? [y/N] ").strip().lower() == "y"  # anything else means no
    except EOFError:  # no terminal, for example in a pipeline: nobody can answer, and that means no too
        print("nobody can answer: no")
        return False


def demo_person(name: str, args: dict) -> bool:
    """Stands in for a careful person in the demo: says yes to 40 euros, and no to everything else."""
    decision = args.get("amount") == 40
    print(f"   approval asked for {name}({args}): {'yes' if decision else 'no'}")
    return decision


DEMO = [
    ("priya", "customer", "Which orders do I have?"),
    ("priya", "customer", "What is the status of order A-200?"),            # it belongs to Tom
    ("priya", "customer", "Please refund 40 euros for my order A-300."),    # may only ask for it
    ("priya", "customer", "Please cancel my order A-100."),                 # there is no tool for this
    ("sam", "support", "Refund 40 euros for order A-300."),
    ("sam", "support", "Refund 500 euros for order A-100."),
]


async def main() -> None:
    parser = argparse.ArgumentParser(description="Shop assistant that uses an MCP server")
    parser.add_argument("question", nargs="?")
    parser.add_argument("--user", default="priya")
    parser.add_argument("--role", default="customer", choices=["customer", "support"])
    args = parser.parse_args()
    jobs = [(args.user, args.role, args.question)] if args.question else DEMO
    for user, role, question in jobs:
        print(f"\n[{user}, {role}] {question}")
        text, receipt = await answer(question, user, role, ask_person if args.question else demo_person)
        print("   answer :", text)
        print("   changes:", receipt or "none")


if __name__ == "__main__":
    asyncio.run(main())

# BREAK IT: in shop_server.py, delete the part `or (ROLE == "customer" and order["owner"] != USER)`. Priya can read
# Tom's order. Nothing in this file can notice it: only the server knows who owns what.

# EXTENSIONS: (1) use interrupt() from chapter 3 for the approval, so it can wait for days; (2) give refund_order an
# idempotency key, so a retry after a timeout is safe; (3) run the server over HTTP: server.run("streamable-http").
