"""
FUNDAMENTALS - Clearing old tool results

In agents the chat itself is rarely the problem. Tool results are: whole files, search pages, JSON dumps.
Once the agent has read a result and acted on it, the raw text is mostly dead weight.

So keep the newest results in full, and replace the older ones with a short note. The tool CALL stays, so the
model still knows what it did. Anthropic calls this one of the safest and lightest forms of compaction.

Make it RESTORABLE: store the full text somewhere and leave a pointer (file path, URL, id). If the model needs
it again, it can fetch it with a tool. That is also "just-in-time" context: carry the pointer, not the content.

Read first:
  - Anthropic, effective context engineering: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
  - Manus, the file system as context: https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus

Run:  python topics/04_clear_old_tool_results.py
"""
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from _common import tokens

storage: dict[str, str] = {}  # stands in for a file system, S3 or a database


def clear_old_results(messages: list, keep_last: int = 1) -> list:
    """Return a copy in which every tool result except the newest `keep_last` is a short pointer."""
    results = [m for m in messages if isinstance(m, ToolMessage)]
    old = results[: max(0, len(results) - keep_last)]
    old_ids = {m.tool_call_id for m in old}

    cleaned = []
    for m in messages:
        if isinstance(m, ToolMessage) and m.tool_call_id in old_ids:
            storage[m.tool_call_id] = m.content  # 1. save the full text
            note = f"[cleared, call load_result('{m.tool_call_id}') to read it again]"
            m = ToolMessage(note, tool_call_id=m.tool_call_id)  # 2. leave a pointer, same id, so it stays valid
        cleaned.append(m)
    return cleaned


def load_result(call_id: str) -> str:
    """You would give this to the agent as a tool."""
    return storage[call_id]


def read_file(name: str, call_id: str) -> list:
    """One tool call and its large result."""
    return [AIMessage("", tool_calls=[{"name": "read_file", "args": {"name": name}, "id": call_id}]),
            ToolMessage(f"contents of {name}: " + "line of code; " * 300, tool_call_id=call_id)]


if __name__ == "__main__":
    messages = [HumanMessage("Find the bug"), *read_file("a.py", "c1"), *read_file("b.py", "c2"), *read_file("c.py", "c3")]
    cleaned = clear_old_results(messages)
    print("before:", tokens(messages), "tokens")
    print("after :", tokens(cleaned), "tokens")
    for m in cleaned:
        if isinstance(m, ToolMessage):
            print("  ", m.content[:70])
    print("restored:", load_result("c1")[:30], "...")

# BREAK IT: call clear_old_results(messages, keep_last=0). It saves the most tokens, but the result the agent
# asked for one second ago is gone too, so a real agent may simply read the same file again, and again.
