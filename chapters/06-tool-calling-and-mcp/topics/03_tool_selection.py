"""
FUNDAMENTALS - Helping the model choose the right tool

Every tool definition is sent on EVERY call. Many tools cost tokens and make the choice harder, above all when two of
them look alike. In Anthropic's example, 58 tools used about 55,000 tokens before the first question.

First, design fewer and better tools:
  * One tool per user goal, not one per API endpoint. Prefer reschedule_delivery over get_slots + lock_slot + save_slot.
  * Say what it does, when to use it, and when NOT to. Clear parameter names: order_id, not id.
  * Common prefixes when there are several systems: orders_get, billing_get.
If you still have dozens, do not show all of them: SELECT a few per request. Either by category (a router, chapter 2)
or by searching the descriptions, which is the idea behind Anthropic's "tool search".

The search here counts shared words, to keep the script small. Real systems use a search engine or embeddings.

Read first:
  - Anthropic, writing tools for agents: https://www.anthropic.com/engineering/writing-tools-for-agents
  - Anthropic, advanced tool use (tool search): https://www.anthropic.com/engineering/advanced-tool-use

Run:  python topics/03_tool_selection.py
"""
import json
import re

import _common  # noqa: F401  (sets the console to UTF-8)

CATALOG = {
    "orders_get": "Get status and delivery date of one order. Use for 'where is my order or parcel'.",
    "orders_cancel": "Cancel an order that was not shipped yet. Not for returns.",
    "billing_get_invoice": "Get the invoice of an order as a PDF link.",
    "billing_refund": "Pay money back for a delivered order. Not for cancelling.",
    "account_change_email": "Change the email address of an account.",
    "account_reset_password": "Send a password reset link.",
    "store_opening_hours": "Get opening hours of a store.",
    "store_find_nearest": "Find the nearest store for a city.",
}
STOP_WORDS = {"the", "a", "an", "of", "my", "is", "for", "to", "i", "me", "or", "not", "one", "it", "and", "that", "was"}


def words(text: str) -> set[str]:
    return set(re.findall(r"[a-z]+", text.lower())) - STOP_WORDS


def select_tools(question: str, limit: int = 2) -> list[str]:
    """Return the best matching tools. Only these definitions are sent to the model."""
    scores = {name: len(words(question) & words(name + " " + text)) for name, text in CATALOG.items()}
    ranked = sorted((n for n in scores if scores[n] > 0), key=lambda n: (-scores[n], n))
    return ranked[:limit]


def estimated_tokens(names) -> int:
    return len(json.dumps({n: CATALOG[n] for n in names})) // 4  # about 4 characters per token


if __name__ == "__main__":
    print(f"all {len(CATALOG)} tools: ~{estimated_tokens(CATALOG)} tokens on every call\n")
    for question in ("Where is my parcel?", "I want a refund for my order", "I forgot my password", "Tell me a joke"):
        chosen = select_tools(question)
        print(f"{question:30} -> {chosen} (~{estimated_tokens(chosen)} tokens)")

# BREAK IT: replace the description of orders_get with "Order endpoint." The parcel question now finds no tool at all.
# The code of the tool is still perfect. For the model, the description IS the tool.
