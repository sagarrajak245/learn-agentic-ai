"""
FUNDAMENTALS - The agent registry

How many agents run in your company? Who may switch them off? If nobody knows, that is the real problem. A REGISTRY is a
list with one entry per agent:

  owner      a person who is still here and answers questions. Not "the AI team"
  purpose    one sentence. Everything else is not allowed
  tools      the allowed ones (topic 04)
  risk tier  low, medium, high. It decides about approvals (topic 07)
  review     a date. After it, the agent stops until somebody has looked at it again

It only helps if it is ENFORCED: an agent that is not in the list gets no token. Then nobody can forget to register.

An agent without an owner is an ORPHAN. It keeps running with its rights and its bill, and nobody reads its alerts.

Read first:
  - NIST AI risk management framework 1.0: https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf

Run:  python topics/06_agent_registry.py
"""
from dataclasses import dataclass
from datetime import date

import _common  # noqa: F401

TODAY = date(2026, 12, 27)  # fixed, so that the lesson always shows the same result
EMPLOYEES = {"sam", "mia"}
HIGH_RISK_TOOLS = {"refund", "delete_customer"}


@dataclass
class Agent:
    owner: str
    purpose: str
    tools: set[str]
    tier: str
    review: date


REGISTRY = {
    "faq-agent": Agent("mia", "answers questions from the help pages", {"search_docs"}, "low", date(2027, 6, 1)),
    "refund-agent": Agent("sam", "prepares refunds up to 50 euros", {"get_order", "refund"}, "high", date(2027, 2, 1)),
    "old-report": Agent("lee", "weekly report", {"get_order"}, "low", date(2027, 3, 1)),
    "summer-test": Agent("mia", "test", {"get_order", "refund"}, "low", date(2026, 8, 31)),
}
RUNNING = ["faq-agent", "refund-agent", "old-report", "summer-test", "copy-of-refund-agent-2"]


def problems(name: str) -> list[str]:
    agent = REGISTRY.get(name)
    if agent is None:
        return ["not registered"]
    found = []
    if agent.owner not in EMPLOYEES:
        found.append(f"owner {agent.owner} has left the company")
    if agent.review < TODAY:
        found.append(f"review was due on {agent.review}")
    if agent.tools & HIGH_RISK_TOOLS and agent.tier != "high":
        found.append(f"tier is {agent.tier}, but it can use {sorted(agent.tools & HIGH_RISK_TOOLS)}")
    if len(agent.purpose.split()) < 3:
        found.append("the purpose says nothing")
    return found


if __name__ == "__main__":
    for name in RUNNING:
        found = problems(name)
        print(f"{name:23} {'gets a token' if not found else 'NO TOKEN: ' + '; '.join(found)}")

# BREAK IT: let problems return [] for an agent that is not registered. The copy of the refund agent gets a token, and no
# list in the company knows that it exists.
