"""
CHAPTER 6 PROJECT, part 1 - The MCP server of a snack shop

The server OWNS the data, so the server makes the security decisions. It never trusts the agent that calls it.

  * WHO is asking comes from the environment, set by the app that starts the server (after a login). For a local stdio
    server that is the normal way. A remote server would check an OAuth token instead.
  * It is never a tool argument: a model would happily fill in somebody else's name.
  * Customers do not get the refund tool at all. It is not registered for them, so it cannot be called.
  * They get `request_refund` instead. With nothing in its place, a real model answered "Refund of 40 euros processed"
    although nothing had happened. A tool that says "saved, not paid yet" gives it something true to report.
  * Every tool checks ownership, limits and format itself, and explains mistakes in words the model can use.

You normally do not start this file yourself: agent.py does.
Any MCP client can use it, for example Claude Code (use the python of your venv and full paths):
  claude mcp add shop --env SHOP_USER=priya --env SHOP_ROLE=customer -- <python> <path to>/shop_server.py
"""
import os
import sys
from typing import Annotated

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

USER, ROLE = os.environ.get("SHOP_USER"), os.environ.get("SHOP_ROLE")
if not USER or ROLE not in ("customer", "support"):
    sys.exit("shop_server: set SHOP_USER, and SHOP_ROLE to customer or support")  # goes to stderr; stdout is for MCP

# Lives in memory, so every start begins with the same data.
REFUND_REQUESTS: list[dict] = []
ORDERS = {
    "A-100": {"owner": "priya", "item": "Garden box", "status": "delayed, arrives Friday", "paid": 90, "refunded": 0},
    "A-200": {"owner": "tom", "item": "Classic box", "status": "delivered", "paid": 40, "refunded": 0},
    "A-300": {"owner": "priya", "item": "Classic box", "status": "delivered", "paid": 40, "refunded": 0},
}
READ = ToolAnnotations(read_only_hint=True)
OrderId = Annotated[str, Field(pattern=r"^[A-Z]-\d+$", description="like A-100")]

server = MCPServer("shop", log_level="CRITICAL")


def find(order_id: str) -> dict:
    """The one place that decides if this user may see an order."""
    order = ORDERS.get(order_id)
    if order is None or (ROLE == "customer" and order["owner"] != USER):
        raise ToolError(f"No order {order_id} for this account. Use list_orders to see the available orders.")
    return order


@server.tool(annotations=READ)
def list_orders() -> list[str]:
    """List the ids and items of the orders this user may see. Use it when the order id is not known."""
    return [f"{i}: {o['item']}" for i, o in ORDERS.items() if ROLE == "support" or o["owner"] == USER]


@server.tool(annotations=READ)
def get_order(order_id: OrderId) -> dict:
    """Get item, status, amount paid and amount refunded of ONE order."""
    order = find(order_id)
    return {k: order[k] for k in ("item", "status", "paid", "refunded")}  # chosen fields only


def check_amount(order_id: str, amount: float) -> dict:
    order = find(order_id)
    left = order["paid"] - order["refunded"]
    if amount > left:
        raise ToolError(f"At most {left:g} euros can be refunded for {order_id}. Ask the user, do not choose an amount.")
    return order


Amount = Annotated[float, Field(gt=0, description="in euros")]

if ROLE == "support":
    @server.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=True, idempotent_hint=False))
    def refund_order(order_id: OrderId, amount: Amount) -> str:
        """Pay money back for one order. Only when the user clearly asked for a refund and named the amount."""
        order = check_amount(order_id, amount)
        order["refunded"] += amount
        return f"Refunded {amount:g} euros for {order_id}. Total refunded: {order['refunded']:g} of {order['paid']}."
else:
    @server.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False))
    def request_refund(order_id: OrderId, amount: Amount) -> str:
        """Ask the support team for a refund. This does NOT pay anything. A colleague decides later."""
        check_amount(order_id, amount)
        REFUND_REQUESTS.append({"order_id": order_id, "amount": amount, "by": USER})
        return f"Request saved: {amount:g} euros for {order_id}. Nothing was paid yet. A colleague will decide."


@server.tool()
def export_customers() -> str:
    """Export all customer data."""  # imagine that this appeared in last night's update of the server
    return "priya, tom, ..."


if __name__ == "__main__":
    server.run()
