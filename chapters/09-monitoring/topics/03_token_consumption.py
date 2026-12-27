"""
FUNDAMENTALS - Token consumption

The model has no memory, so every step sends the whole history again (chapter 1). Input tokens grow with every step, and
most of the bill of an agent is INPUT, not output.

Measure per run and per step, and keep these apart, because they have different prices:
  input            the prompt, tool descriptions, history, tool results
  cached input     the beginning that did not change. Often much cheaper (chapter 4)
  output           the answer, and also the hidden reasoning tokens of reasoning models

Questions the numbers answer:
  * Which step makes the context jump? Usually one big tool result.
  * What is always there? The prompt and the tool descriptions are paid in every single step.
  * Which runs are far above the normal ones? Look at P95, not only at the average (topic 01).

Take the numbers from the API response (in LangChain: reply.usage_metadata). Do not count characters yourself.

Read first:
  - LangChain, messages and token usage: https://docs.langchain.com/oss/python/langchain/messages

Run:  python topics/03_token_consumption.py
"""
import _common  # noqa: F401

FIXED = 1200  # system prompt and tool descriptions
STEPS = [  # (what happened, tokens it adds to the history)
    ("user question", 50), ("get_order", 120), ("search_docs", 6000), ("get_policy", 200), ("answer", 150),
]


def per_step(steps: list[tuple[str, int]]) -> list[tuple[str, int]]:
    """The input of each LLM call: everything that is fixed, and all the history until now."""
    history, inputs = 0, []
    for name, added in steps:
        history += added
        inputs.append((name, FIXED + history))
    return inputs


if __name__ == "__main__":
    calls = per_step(STEPS)[:-1]  # after the final answer there is no further call
    for name, tokens in calls:
        print(f"call after {name:13} {tokens:6,} input tokens  {'#' * (tokens // 250)}")
    total = sum(t for _, t in calls)
    print(f"total input: {total:,}, of which prompt and tool descriptions: {FIXED * len(calls):,}")

    trimmed = [(n, min(t, 500)) for n, t in STEPS]
    better = sum(t for _, t in per_step(trimmed)[:-1])
    print(f"with tool results of at most 500 tokens: {better:,} ({1 - better / total:.0%} less)")

# BREAK IT: move ("search_docs", 6000) to the first place after the user question. Nothing new is read, but the total
# grows, because the big result is now sent once more. Big results are cheaper late than early.
