"""
FUNDAMENTALS - Why sending the full conversation on every call is poor design

It is the default in most demos, and it works for 5 turns. Then four things go wrong:
  1. COST    - every call pays again for every old message. Turn 40 resends turns 1 to 39. The prompt grows in
               a straight line, so the TOTAL you pay grows with the square of the number of turns.
  2. QUALITY - models use long inputs less reliably ("context rot"), and facts in the middle are easiest to miss.
  3. STALE   - old facts stay beside new ones. The model has to guess which address is the current one.
  4. LIMIT   - one day the window is full and the call fails, usually for your most active user.
A larger context window only helps with number 4.

Prompt caching (topic 07) makes the repeated part cheaper. It does not fix 2, 3 or 4.

Read first:
  - Chroma, Context Rot (18 models tested): https://research.trychroma.com/context-rot
  - Lost in the Middle (paper): https://arxiv.org/abs/2307.03172

Run:  python topics/02_why_full_history_is_costly.py
"""
from langchain_core.messages import AIMessage, HumanMessage

from _common import tokens

WINDOW = 10  # the alternative: send only the last 10 messages (5 turns)


def total_input_tokens(turns: int, window: int | None) -> int:
    """Add up the input tokens of every call in a conversation. window=None means full history."""
    history, total = [], 0
    for n in range(turns):
        history.append(HumanMessage(f"question {n}: " + "some words " * 20))
        sent = history if window is None else history[-window:]
        total += tokens(sent)  # what this one call costs
        history.append(AIMessage(f"answer {n}: " + "some words " * 40))
    return total


if __name__ == "__main__":
    print("turns | full history | last 10 only")
    for turns in (10, 20, 40, 80):
        print(f"{turns:5} | {total_input_tokens(turns, None):12,} | {total_input_tokens(turns, WINDOW):12,}")
    # Look down the columns: doubling the turns costs about 4x with full history, about 2x with a window.

    # Problem 3, stale facts: both addresses are in the prompt, and nothing says which one counts.
    history = ["user: ship it to 12 Hill Street", "user: actually I moved, use 9 Lake Road"]
    facts = {}
    facts["address"] = "12 Hill Street"
    facts["address"] = "9 Lake Road"  # a state key is overwritten, so there is only one truth
    print("\nhistory:", history)
    print("state  :", facts)

# BREAK IT: set WINDOW = 200. The two columns become equal: a window larger than the chat protects nothing.
