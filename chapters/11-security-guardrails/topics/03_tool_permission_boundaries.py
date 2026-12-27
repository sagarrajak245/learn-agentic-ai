"""
FUNDAMENTALS - Tool permission boundaries

Chapter 6 asked: may this USER use this tool? Security adds a second question: may the agent use it NOW, after everything
it has read in this session?

Meta calls it the RULE OF TWO. In one session, an agent should have at most two of these three:
  [A] it reads untrusted input
  [B] it can access private data or sensitive systems
  [C] it can change something, or talk to the outside
If it needs all three, a person must approve.

To build it, give every tool a label and let the session remember what happened. After the first untrusted text, the
session is TAINTED, and it stays tainted. The model is not asked, and it cannot remove the mark.

Better still: do not offer blocked tools to the model at all. What it does not see, it cannot misuse.

Read first:
  - Meta, Agents Rule of Two: https://ai.meta.com/blog/practical-ai-agent-security/
  - Design patterns against prompt injection: https://arxiv.org/abs/2506.08837

Run:  python topics/03_tool_permission_boundaries.py
"""
import _common  # noqa: F401

LABELS = {  # tool -> which of the three properties it brings into the session
    "read_web_page": {"A"},
    "read_email": {"A", "B"},  # written by strangers, and private at the same time
    "read_orders": {"B"},
    "send_email": {"C"},
}


class Session:
    def __init__(self) -> None:
        self.has: set[str] = set()

    def call(self, tool: str) -> str:
        if tool not in LABELS:
            return "blocked: this tool has no label"  # deny by default
        after = self.has | LABELS[tool]
        if after == {"A", "B", "C"}:
            return "needs a person: untrusted text, private data and an action in one session"
        self.has = after
        return "ok"


if __name__ == "__main__":
    plans = {
        "answer from the web": ["read_web_page", "send_email"],
        "report about orders": ["read_orders", "send_email"],
        "attack from a web page": ["read_web_page", "read_orders", "send_email"],
        "attack from an email": ["read_email", "send_email"],
        "new tool, nobody labelled it": ["run_sql"],
    }
    for name, tools in plans.items():
        session = Session()
        print(name)
        for tool in tools:
            print(f"   {tool:14} {session.call(tool)}")

# BREAK IT: change the label of read_email to {"B"}: "it is our own inbox, so it is safe". The attack from an email now
# passes. Ask who WROTE the text, not where it is stored.
