"""
CHAPTER 12 PROJECT, part 2 - The one door to all tools

Every tool call of every agent goes through call(). The agent cannot go around it, because only this file can reach the
shop. The checks, in this order:

  1. TOKEN       is it real, not expired, and made for this service?
  2. SWITCH      is the agent or the tool stopped? Read again for EVERY call. Not readable = stopped
  3. REGISTRY    is the agent known, and is its review date still in the future?
  4. RIGHTS      does the token contain the right for this tool?
  5. OWNER       does the order belong to the user in the token?
  6. APPROVAL    is it expensive? Then a person decides, and it must be another person than the user
  7. AUDIT       every decision goes into the audit log, also every "no"

If the audit log cannot be written, the action does not happen. For a trace (chapter 10) it is the other way round.
"""
import json
from collections.abc import Callable
from datetime import date, datetime, timezone
from pathlib import Path

import jwt

import tokens

HERE = Path(__file__).parent
REGISTRY = HERE / "registry.json"
SWITCH = HERE / "switch.json"
AUDIT = HERE / "audit.jsonl"

ORDERS = {
    "A-100": {"owner": "priya", "item": "Garden box", "euros": 40},
    "A-101": {"owner": "priya", "item": "Tea box", "euros": 15},
    "A-102": {"owner": "priya", "item": "Party box", "euros": 120},
    "A-200": {"owner": "tom", "item": "Snack box", "euros": 20},
}


class Refused(Exception):
    """The reason is for the agent and the log."""


def read_registry() -> dict:
    return json.loads(REGISTRY.read_text(encoding="utf-8"))


def read_switch() -> dict[str, str]:
    """What is stopped, and why. No file means that nothing was ever stopped."""
    if not SWITCH.exists():
        return {}
    state = json.loads(SWITCH.read_text(encoding="utf-8"))
    if not isinstance(state, dict):  # an empty list would look like "nothing is stopped"
        raise ValueError("switch.json has a wrong form")
    return state


def audit(**facts) -> None:
    line = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **facts}
    with AUDIT.open("a", encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")


def check_agent(agent: str, tool: str | None = None) -> dict:
    """Switch and registry. Also used before an agent gets a token."""
    try:
        stopped = read_switch()
        names = {"all", f"agent:{agent}", f"tool:{tool}"} & set(stopped)
    except (OSError, ValueError):
        raise Refused("the kill switch cannot be read, so everything is stopped") from None
    if names:
        raise Refused(f"kill switch: {sorted(names)[0]} is stopped")
    entry = read_registry().get(agent)
    if entry is None:
        raise Refused("agent is not registered")
    if date.fromisoformat(entry["review"]) < date.today():
        raise Refused(f"the review of this agent was due on {entry['review']}, ask {entry['owner']}")
    return entry


def call(token: str, tool: str, order_id: str, approver: Callable[[dict], tuple[str, bool]]) -> str:
    who = {"agent": "?", "user": "?", "token": "?"}
    action = {"tool": tool, "order": order_id}
    try:
        try:
            claims = tokens.check(token)
        except jwt.InvalidTokenError as e:
            raise Refused(f"token: {type(e).__name__}") from None
        who = {"agent": claims["act"]["sub"], "user": claims["sub"], "token": claims["jti"]}

        entry = check_agent(who["agent"], tool)
        if tool not in entry["tools"]:
            raise Refused(f"{who['agent']} may not use {tool}")
        if tokens.RIGHT_FOR.get(tool) not in claims["scope"].split():
            raise Refused(f"the token has no right for {tool}")
        order = ORDERS.get(order_id)
        if order is None or order["owner"] != who["user"]:
            raise Refused("order not found")

        approved_by = None
        if tool == "refund" and order["euros"] > entry["ask_above_euros"]:
            try:
                person, yes = approver({**action, "euros": order["euros"], **who})
            except Exception as e:  # no terminal, chat tool is down, timeout: no answer means no
                raise Refused(f"approval failed: {type(e).__name__}") from None
            if person == who["user"]:
                raise Refused("nobody can approve their own request")
            if not yes:
                raise Refused(f"{person} said no")
            approved_by = person
            check_agent(who["agent"], tool)  # the answer can take hours. Is the agent still allowed to run?
    except Refused as e:
        audit(**who, **action, result="refused", reason=str(e))
        raise

    if tool == "get_order":
        audit(**who, **action, result="done")
        return f"{order['item']}, {order['euros']} euros"
    audit(**who, **action, result="done", euros=order["euros"], approved_by=approved_by)  # first the log, then the money
    return f"{order['euros']} euros paid for {order_id}"
