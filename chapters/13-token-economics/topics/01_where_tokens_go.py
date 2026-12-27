"""
FUNDAMENTALS - Where do the tokens go?

Do not optimize what you have not measured. First make a list with one line per LLM call (chapter 9 records it), and then
look at it in two ways:
  BY NODE    which step of the agent is expensive?
  BY PART    what fills the input: prompt, tool descriptions, history, tool results, the question?

Typical surprises:
  * The question of the user is nearly nothing. Tool descriptions and tool results are nearly everything.
  * There is overhead you never wrote. We sent the word "hi" to gpt-oss-120b on Groq: 72 input tokens.
  * Reasoning models think in hidden tokens. In the same test, 18 of 20 output tokens were reasoning.
  * Agents read much more than they write. Manus reports about 100 input tokens for 1 output token.

Then use the 80/20 rule: find the one or two biggest numbers, and ignore the rest for now.

Read first:
  - Manus, context engineering: https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus

Run:  python topics/01_where_tokens_go.py
"""
from collections import Counter

from _common import cost

# One task. node, model, input by part, output tokens
CALLS = [
    ("classify", "big", {"prompt": 400, "tools": 0, "history": 1500, "tool results": 0, "question": 30}, 60),
    ("choose tool", "big", {"prompt": 900, "tools": 2600, "history": 1500, "tool results": 0, "question": 30}, 90),
    ("choose tool", "big", {"prompt": 900, "tools": 2600, "history": 1500, "tool results": 7000, "question": 30}, 80),
    ("answer", "big", {"prompt": 900, "tools": 2600, "history": 1500, "tool results": 7400, "question": 30}, 220),
]


def bars(title: str, numbers: Counter) -> None:
    print(title)
    total = sum(numbers.values())
    for name, value in numbers.most_common():
        print(f"   {name:13} {value / total:5.0%} {'#' * round(value / total * 40)}")


if __name__ == "__main__":
    by_node, by_part = Counter(), Counter()
    for node, model, parts, out in CALLS:
        by_node[node] += cost(model, sum(parts.values()), out)
        by_part.update(parts)
        by_part["output"] += out
    print(f"one task: ${sum(by_node.values()):.5f}, one million tasks: ${sum(by_node.values()) * 1_000_000:,.0f}\n")
    bars("money by node", by_node)
    bars("tokens by part", by_part)

# BREAK IT: make the question 10 times longer (300 instead of 30). Nearly nothing changes. Then make the tool result 10
# times shorter (700 and 1100). Now you know what is worth your time.
