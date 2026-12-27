"""
FUNDAMENTALS - Least privilege, tool by tool

LEAST PRIVILEGE: everybody gets only the rights that the task needs, and only as long as it needs them. For agents this
matters more than for people, because an agent can be tricked (chapter 11), and it is fast.

  * Every tool names the ONE right it needs. A tool without an entry cannot run: DENY BY DEFAULT.
  * Cut rights small. "orders:write" hides refund, delete, and change address in one word.
  * Look at what is really used. Rights that nobody used for 90 days are only good for an attacker.
  * Limits belong to the right: "refund up to 50 euros" is smaller than "refund".

Rights grow quietly. Somebody adds one for a test, and nobody removes it. So compare granted and used rights regularly,
by script.

Read first:
  - OWASP agentic applications, ASI03 identity and privilege abuse: https://genai.owasp.org/top-10-for-agentic-applications-2026/

Run:  python topics/04_least_privilege.py
"""
import _common  # noqa: F401

NEEDS = {"get_order": "orders:read", "refund": "orders:refund", "search_docs": "docs:read"}
GRANTED = {
    "refund-agent": {"orders:read", "orders:refund", "customers:export", "docs:read"},
    "faq-agent": {"docs:read"},
}
MAX_EUROS = {"refund-agent": 50}
USED_LAST_90_DAYS = {"refund-agent": {"orders:read", "orders:refund"}, "faq-agent": {"docs:read"}}


def decide(agent: str, tool: str, args: dict) -> str:
    right = NEEDS.get(tool)
    if right is None:
        return "no: this tool has no entry"
    if right not in GRANTED.get(agent, set()):
        return f"no: {agent} does not have {right}"
    if tool == "refund" and args["euros"] > MAX_EUROS.get(agent, 0):
        return f"no: more than {MAX_EUROS.get(agent, 0)} euros"
    return "yes"


if __name__ == "__main__":
    calls = [("refund-agent", "refund", {"euros": 40}), ("refund-agent", "refund", {"euros": 900}),
             ("faq-agent", "refund", {"euros": 1}), ("faq-agent", "search_docs", {}),
             ("refund-agent", "delete_order", {}), ("new-agent", "search_docs", {})]
    for agent, tool, args in calls:
        print(f"{agent:13} {tool:13} {str(args):15} {decide(agent, tool, args)}")

    print("\nrights that nobody uses:")
    for agent, rights in GRANTED.items():
        print(f"   {agent:13} {sorted(rights - USED_LAST_90_DAYS[agent]) or 'none, well done'}")

# BREAK IT: change `if right is None` to return "yes", because "we will add the entry later". The agent can now call
# delete_order. With deny by default, forgetting something causes an error. Without it, it causes a hole.
