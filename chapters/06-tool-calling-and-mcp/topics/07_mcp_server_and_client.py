"""
FUNDAMENTALS - MCP: one plug for all tools

Without a standard, every app needs its own code for every tool. The Model Context Protocol (MCP) defines how an app
finds and calls tools, so a server written once works in Claude, VS Code, your own agent, and others.

  SERVER - offers TOOLS (actions), RESOURCES (data to read) and PROMPTS (templates)
  CLIENT - connects to one server, lists what it offers, and calls it
  HOST   - the app with the model in it. It owns the clients, and it decides what is allowed.
Transports: STDIO (the client starts the server as a local process) or STREAMABLE HTTP (a remote server).

MCP does not replace tool calling. The model still writes a tool call (topic 01), and the host forwards it.

ANNOTATIONS such as read_only_hint are only hints by the server's author. A bad server can lie, so never use them as
your only protection.

Careful with old tutorials: this is version 2 of the Python SDK. FastMCP is now MCPServer, and Client replaces the
streams + ClientSession + initialize() of version 1.

Read first:
  - What is new in SDK v2: https://py.sdk.modelcontextprotocol.io/whats-new/
  - Tool annotations, what hints can and cannot do: https://blog.modelcontextprotocol.io/posts/2026-03-16-tool-annotations/

Run:  python topics/07_mcp_server_and_client.py      (it starts itself a second time, as the server)
"""
import asyncio
import sys

from mcp import Client, StdioServerParameters
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

# ---------------------------------------------------------------- SERVER
server = MCPServer("shop", instructions="Read orders of the snack shop.",
                   log_level="CRITICAL")  # quiet for this lesson; normally the full error goes to the server log
ORDERS = {"A-100": "delayed, arrives Friday"}


@server.tool(annotations=ToolAnnotations(read_only_hint=True))
def get_order(order_id: str) -> str:
    """Get the status of one order. The id looks like A-100."""  # type hints + this text become the schema
    if order_id not in ORDERS:
        raise ToolError(f"No order {order_id}. Ids look like A-100.")  # this text reaches the model
    return ORDERS[order_id]


@server.tool()
def buggy() -> str:
    """Always crashes."""
    raise RuntimeError("password=hunter2 in connection string")  # an unexpected error


@server.resource("shop://policy")
def policy() -> str:
    """The return policy."""
    return "Returns are free within 30 days."


# ---------------------------------------------------------------- CLIENT
async def use_server() -> None:
    # Start this same file as a separate process and talk to it over stdin/stdout.
    params = StdioServerParameters(command=sys.executable, args=[__file__, "--serve"])
    async with Client(params, read_timeout_seconds=20) as client:
        for t in (await client.list_tools()).tools:
            print(f"tool: {t.name} | {t.description} | arguments: {list(t.input_schema['properties'])}")

        for name, args in (("get_order", {"order_id": "A-100"}), ("get_order", {"order_id": "7"}), ("buggy", {})):
            result = await client.call_tool(name, args)
            print(f"{name}({args}) -> is_error={result.is_error}, text={result.content[0].text!r}")

        policy_text = await client.read_resource("shop://policy")
        print("resource:", policy_text.contents[0].text)


if __name__ == "__main__":
    if "--serve" in sys.argv:
        server.run()  # stdio is the default. Do not print() here: stdout belongs to the protocol
    else:
        asyncio.run(use_server())

# BREAK IT: change ToolError to ValueError in get_order. The model no longer learns what was wrong, only "Error
# executing tool get_order". The SDK hides unexpected errors on purpose: look at what `buggy` would have leaked.
