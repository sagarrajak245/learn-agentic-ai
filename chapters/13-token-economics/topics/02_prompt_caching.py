"""
FUNDAMENTALS - Prompt caching, in money

Chapter 4 showed HOW to write a prompt that can be cached: stable text first, changing text last. This topic shows when
caching pays, because providers have different rules (December 2026):

  Groq        automatic. Cached input costs 50%. No extra price for writing
  Anthropic   writing costs 1.25x (lives 5 minutes) or 2x (1 hour), reading costs 0.1x or less
  OpenAI      similar for new models: writing costs extra, reading costs 0.1x or less

So with a write price, a cache can also make things MORE expensive: if you write and nobody reads before it expires.

What destroys the cache:
  * a change near the beginning. Tools come before the system prompt, and the system prompt before the messages. If you
    add one tool, everything after it is new
  * a clock, a request ID or a random order in the prompt
  * too short text. Below a minimum (often about 1,000 tokens), nothing is cached, and there is no error

Measure the HIT RATE = cached input tokens / all input tokens. Do not hope, look at the usage numbers.

Read first:
  - Groq: https://console.groq.com/docs/prompt-caching
  - Anthropic: https://platform.claude.com/docs/en/build-with-claude/prompt-caching
  - OpenAI: https://developers.openai.com/api/docs/guides/prompt-caching

Run:  python topics/02_prompt_caching.py
"""
import _common  # noqa: F401

PREFIX, REST = 5000, 300  # tokens: stable part, changing part
RULES = {  # price compared with normal input: (write, read, minutes it lives)
    "no cache": (1.0, 1.0, 0),
    "free write, read 0.5": (1.0, 0.5, 120),
    "write 1.25, read 0.1": (1.25, 0.1, 5),
}


def price(rule: tuple, minutes_between: float, calls: int = 100) -> float:
    """Average price of one call, in units of 'one normal input token'. Every read makes the cache live longer."""
    write, read, lives = rule
    total = 0.0
    for i in range(calls):
        hit = i > 0 and minutes_between <= lives
        total += PREFIX * (read if hit else write) + REST
    return total / calls


if __name__ == "__main__":
    print("price of one call, 'no cache' = 100%")
    print(f"{'one call every':22} " + "  ".join(f"{name:>20}" for name in RULES))
    base = price(RULES["no cache"], 0)
    for minutes in (1, 4, 10, 180):
        print(f"{minutes:3} minutes{'':11} " + "  ".join(f"{price(r, minutes) / base:20.0%}" for r in RULES.values()))
    # With one call every 10 minutes, the strong cache is a bad deal: it is written each time and never read.

# BREAK IT: set PREFIX, REST = 300, 5000, like a prompt with the date in the first line. The cache still works perfectly,
# and you save only 3 to 5%: there is nearly nothing stable to reuse.
