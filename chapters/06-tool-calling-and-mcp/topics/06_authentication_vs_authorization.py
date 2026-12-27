"""
FUNDAMENTALS - Authentication vs authorization

  AUTHENTICATION: who are you?            (login, token)        -> once per request
  AUTHORIZATION:  may you do THIS action
                  on THIS object?         (role + ownership)    -> on EVERY tool call

The agent works for a user, so it must never be able to do more than that user. If the agent has its own powerful
account and follows the user's wishes, the user gets that power for free. This is called the CONFUSED DEPUTY.

Rules:
  * The identity comes from your server's session. It is never a tool argument: the model would fill it in, and the
    model believes what the chat says.
  * Check inside the tool, just before the action. Rules in the prompt are wishes, not a control.
  * Check the role AND the ownership. "Customers may read orders" is not "Priya may read Tom's order".
  * Not shown is not the same as not allowed. Hiding a tool helps the model, only the check protects you.

Read first:
  - MCP security best practices (confused deputy): https://modelcontextprotocol.io/docs/tutorials/security/security_best_practices
  - OWASP, authorization cheat sheet: https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html

Run:  python topics/06_authentication_vs_authorization.py
"""
from dataclasses import dataclass

import _common  # noqa: F401


@dataclass(frozen=True)
class Caller:
    name: str
    role: str


SESSIONS = {"token-1": Caller("priya", "customer"), "token-2": Caller("sam", "support")}
PERMISSIONS = {"customer": {"read_order"}, "support": {"read_order", "refund_order"}}
ORDERS = {"A-100": "priya", "A-200": "tom"}  # order -> owner


def authenticate(token: str) -> Caller:
    if token not in SESSIONS:
        raise PermissionError("not logged in")
    return SESSIONS[token]


def authorize(caller: Caller, action: str, order_id: str) -> None:
    if action not in PERMISSIONS[caller.role]:
        raise PermissionError(f"role '{caller.role}' may not {action}")
    if caller.role == "customer" and ORDERS.get(order_id) != caller.name:
        # The same message for "not yours" and "does not exist". Otherwise people can find out which ids are real.
        raise PermissionError(f"no order {order_id} for this account")


def run_tool(token: str, action: str, order_id: str) -> str:
    """The single door for all tools, so nobody can forget the check."""
    try:
        caller = authenticate(token)
        authorize(caller, action, order_id)
        return f"OK {action} {order_id} for {caller.name}"
    except PermissionError as e:
        return f"DENIED {e}"


if __name__ == "__main__":
    for token, action, order_id, why in [
        ("token-1", "read_order", "A-100", "own order"),
        ("token-1", "read_order", "A-200", "somebody else's order"),
        ("token-1", "read_order", "Z-999", "order does not exist"),
        ("token-1", "refund_order", "A-100", "customer wants a refund"),
        ("token-2", "refund_order", "A-200", "support does a refund"),
        ("stolen", "read_order", "A-100", "unknown token"),
    ]:
        print(f"{why:24} -> {run_tool(token, action, order_id)}")

# BREAK IT: delete the ownership check (the `if caller.role == "customer"` line and its raise). Priya can now read
# Tom's order. The login was right and the role was right. This is one of the most common API security holes.
