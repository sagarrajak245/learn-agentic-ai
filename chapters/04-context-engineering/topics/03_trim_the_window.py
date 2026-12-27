"""
FUNDAMENTALS - Trimming (the sliding window)

The simplest way to manage the window: keep the newest messages that fit a token limit, drop the rest.
No extra LLM call, instant, predictable. The price is that whatever was dropped is forgotten.

Three rules:
  * Count TOKENS, not messages. One tool result can be bigger than fifty chat messages.
  * Always keep the system message.
  * Never separate a tool call from its result. Most providers reject a tool result whose call is missing.
    Starting the window on a human message is an easy way to stay valid.

Trimming here changes only what is SENT. The full list stays in the state (topic 05 changes the state too).

Read first:
  - LangChain short-term memory: https://docs.langchain.com/oss/python/langchain/short-term-memory

Run:  python topics/03_trim_the_window.py
"""
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage, trim_messages

from _common import tokens

history = [
    SystemMessage("You are a support agent."),
    HumanMessage("My name is Priya and I am allergic to nuts."),
    AIMessage("Noted, Priya."),
    HumanMessage("Where is order A-100?"),
    AIMessage("", tool_calls=[{"name": "get_order", "args": {"id": "A-100"}, "id": "call_1"}]),
    ToolMessage("A-100: delayed, arrives Friday", tool_call_id="call_1"),
    AIMessage("It arrives on Friday."),
    HumanMessage("Can I change the address?"),
]


def last_messages(max_tokens: int) -> list:
    return trim_messages(
        history,
        max_tokens=max_tokens,
        token_counter=tokens,
        strategy="last",       # keep the newest
        include_system=True,   # the system message always survives
        start_on="human",      # never start in the middle of a tool call
    )


def is_valid(messages: list) -> bool:
    """Every tool result must come after the message that asked for it."""
    asked = set()
    for m in messages:
        if isinstance(m, AIMessage):
            asked.update(call["id"] for call in m.tool_calls)
        if isinstance(m, ToolMessage) and m.tool_call_id not in asked:
            return False
    return True


if __name__ == "__main__":
    for limit in (200, 100, 55):
        kept = last_messages(limit)
        print(f"limit {limit:3}: kept {[m.type for m in kept]} | valid: {is_valid(kept)}")
    # The allergy was in the first human message. After trimming, the model does not know about it.
    print("knows about the allergy:", "allergic" in str(last_messages(100)))

# BREAK IT: delete the start_on line. At limit 55 the window now starts with a tool result whose call was cut
# off, and is_valid turns False. A real API would probably answer with a 400 error.
