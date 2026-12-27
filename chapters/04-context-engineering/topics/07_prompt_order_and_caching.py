"""
FUNDAMENTALS - Put stable text first, so the provider can cache it

Providers can remember the work done on the START of a prompt. If the next prompt begins with exactly the same
text, that part is cheaper and faster. The match runs from the first character and stops at the first
difference. Everything after that point is paid in full.

So the order matters:
    instructions -> tool definitions -> examples -> summary/facts -> recent chat -> today's date, new question
    (never changes)                                                               (changes on every call)

Typical mistakes: a timestamp or user id on line one, tools in a random order, rewriting old messages on every
turn. This is also why you should compact rarely and in big steps: every compaction changes the prefix.

On Groq this is automatic for gpt-oss-120b, with a 50% discount on cached input tokens (checked December 2026).
A hit is not guaranteed, so never build a cost estimate on it without measuring.

Read first:
  - Groq prompt caching: https://console.groq.com/docs/prompt-caching
  - Manus on cache hit rate: https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus

Run:  python topics/07_prompt_order_and_caching.py      (with a key it also asks Groq for the real numbers)
"""
import os

from _common import get_llm, llm_is_live

RULES = "\n".join(f"Rule {n}: be polite, be short, and never promise a delivery date." for n in range(1, 90))


def date_first(now: str, question: str) -> str:
    return f"Time: {now}\n{RULES}\nQuestion: {question}"


def date_last(now: str, question: str) -> str:
    return f"{RULES}\nTime: {now}\nQuestion: {question}"


# The same two requests, one second apart, built both ways.
REQUESTS = [("10:00:01", "Where is my order?"), ("10:00:02", "Can I get a refund?")]


def shared_start(build) -> float:
    """Which share of the second prompt is identical to the start of the first?"""
    a, b = (build(*r) for r in REQUESTS)
    return len(os.path.commonprefix([a, b])) / len(b)


if __name__ == "__main__":
    for build in (date_first, date_last):
        print(f"{build.__name__:10}: {shared_start(build):6.1%} of the prompt can be reused")

    if llm_is_live():
        for build in (date_first, date_last):
            for request in REQUESTS:
                usage = get_llm().invoke(build(*request)).usage_metadata
                cached = usage.get("input_token_details", {}).get("cache_read", 0)
                print(f"Groq, {build.__name__:10}: {usage['input_tokens']} input tokens, {cached} from cache")
        # Often you will see 0 from cache. While writing this chapter, 3 runs gave one hit (1536 tokens, for
        # date_last). Run it a few times. Prompt order only makes a hit POSSIBLE; measure your real hit rate.

# BREAK IT: put f"Request {now}. " in front of RULES in date_last. One small text at the front, and the reusable
# part falls to almost nothing.
