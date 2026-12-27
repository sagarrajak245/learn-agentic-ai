"""
FUNDAMENTALS - Token budgets

The window is shared by the input AND the answer. So plan it like money:
    budget for input = window - space reserved for the answer
Then give each part a priority, and fill the budget from the most important to the least important.
  * REQUIRED parts (instructions, the question) must fit. If they do not, raise an error. Never cut them silently.
  * OPTIONAL parts (documents, examples, old chat) go in only while there is room.
Log what was left out. "The document did not fit" explains many wrong answers, and nobody sees it otherwise.

Set the budget well BELOW the model's limit. The limit is where calls fail; quality, cost and speed get worse
long before that. Find your number by testing on your own task.

Read first:
  - Anthropic, effective context engineering (the attention budget): https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents

Run:  python topics/06_token_budget.py
"""
from langchain_core.messages import HumanMessage

from _common import tokens


def size(text: str) -> int:
    return tokens([HumanMessage(text)])


def fill_budget(parts: list[dict], window: int, reserve_for_answer: int) -> tuple[list[str], list[str]]:
    """Choose which parts to send. Returns (used names, dropped names)."""
    left = window - reserve_for_answer
    used, dropped = [], []
    # False sorts before True, so required parts come first. After that, the lowest priority number wins.
    for part in sorted(parts, key=lambda p: (not p["required"], p["priority"])):
        cost = size(part["text"])
        if cost <= left:
            used.append(part["name"])
            left -= cost
        elif part["required"]:
            raise ValueError(f"required part '{part['name']}' needs {cost} tokens, only {left} left")
        else:
            dropped.append(part["name"])
    return used, dropped


parts = [
    {"name": "old chat",     "required": False, "priority": 4, "text": "chat " * 400},
    {"name": "best doc",     "required": False, "priority": 1, "text": "policy " * 150},
    {"name": "instructions", "required": True,  "priority": 0, "text": "You are a support agent. " * 10},
    {"name": "summary",      "required": False, "priority": 2, "text": "Priya, order A-100, late. " * 5},
    {"name": "second doc",   "required": False, "priority": 3, "text": "policy " * 150},
    {"name": "question",     "required": True,  "priority": 0, "text": "Where is my order?"},
]

if __name__ == "__main__":
    for window in (2000, 1000, 600):
        used, dropped = fill_budget(parts, window, reserve_for_answer=200)
        print(f"window {window}: use {used}\n             drop {dropped}")
    try:
        fill_budget(parts, window=250, reserve_for_answer=200)
    except ValueError as e:
        print("window 250: ERROR,", e)

# BREAK IT: set "required" to False for the instructions. With window=250 there is no error any more: the agent
# runs without its instructions and nobody is told.
