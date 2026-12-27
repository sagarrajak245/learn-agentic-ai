"""
FUNDAMENTALS - Tool calling is a loop, and YOUR code runs the tools

The model never runs anything. It only writes "please call get_order with order_id=A-100". Then:
  1. you send the messages + the list of tools (name, description, JSON Schema of the arguments)
  2. the model answers with text, or with one or more TOOL CALLS
  3. your code runs each call and appends a ToolMessage with the same id
  4. you send everything again, until the model answers with text
An "agent" is this loop. LangGraph's ToolNode and create_agent do the same with more features.

Always limit the number of steps: a confused model can call tools forever, and you pay for each round.
Some models ask for several tools at once, others one per round (gpt-oss-120b on Groq: one). The loop handles both.

Read first:
  - Groq, local tool calling: https://console.groq.com/docs/tool-use/local-tool-calling

Run:  python topics/01_tool_calling_loop.py
"""
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool

from _common import get_llm

MAX_STEPS = 5
ORDERS = {"A-100": "delayed, arrives Friday", "A-200": "delivered on Monday"}


@tool
def get_order(order_id: str) -> str:
    """Get the delivery status of ONE order. The id looks like A-100."""  # the model reads this text
    return ORDERS.get(order_id, "no such order")


TOOLS = {"get_order": get_order}


def scripted_model(messages: list) -> AIMessage:
    """Offline stand-in: asks for A-100, then A-200, then answers. A real model decides this itself."""
    results = [m.content for m in messages if isinstance(m, ToolMessage)]
    if len(results) < 2:
        order = ["A-100", "A-200"][len(results)]
        return AIMessage("", tool_calls=[{"name": "get_order", "args": {"order_id": order}, "id": f"call_{len(results)}"}])
    return AIMessage(f"A-100 is {results[0]}. A-200 is {results[1]}.")


def run(question: str) -> str:
    llm = get_llm()
    model = llm.bind_tools(list(TOOLS.values())).invoke if llm else scripted_model
    messages = [HumanMessage(question)]
    for step in range(1, MAX_STEPS + 1):
        reply = model(messages)
        messages.append(reply)
        if not reply.tool_calls:
            return reply.content  # text instead of a tool call: finished
        for call in reply.tool_calls:
            print(f"step {step}: the model asks for {call['name']}({call['args']})")
            result = TOOLS[call["name"]].invoke(call["args"])  # OUR code runs it
            messages.append(ToolMessage(result, tool_call_id=call["id"]))
    return "stopped: too many steps"


if __name__ == "__main__":
    print("schema the model sees:", get_order.args)
    print("answer:", run("Where are my orders A-100 and A-200?"))

# BREAK IT: set MAX_STEPS = 1. The tool runs, but the model never gets a turn to use the result: "stopped".
