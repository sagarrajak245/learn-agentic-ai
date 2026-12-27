"""
FUNDAMENTALS - Extraction and consolidation

Saving every message is not memory, it is a log. Two steps turn chat into memory:
  EXTRACTION    - an LLM reads the message and proposes facts worth keeping, as structured data.
  CONSOLIDATION - compare each proposal with what is already saved, then ADD it, UPDATE the old one, or SKIP it.
Without the second step you collect duplicates and contradictions: "lives in Pune" next to "lives in Delhi".

Split the work: the LLM understands language, your CODE decides what is written. With fixed keys (a PROFILE),
consolidation is a simple comparison. With free-text memories you need an LLM there too, and it can be wrong.

When to run it:
  * HOT PATH   - during the reply. Known at once, but the user waits for it.
  * BACKGROUND - after the reply or after the chat. No waiting, but the next message may not know it yet.

Read first:
  - LangChain, memory overview (profile vs collection, hot path vs background): https://docs.langchain.com/oss/python/concepts/memory
  - Microsoft Foundry, what is memory: https://learn.microsoft.com/azure/foundry/agents/concepts/what-is-memory

Run:  python topics/04_extract_and_consolidate.py
"""
import json

from _common import get_llm_reply

KEYS = {"city", "diet", "language"}  # the only things this app wants to remember


def extract(message: str, fake: str) -> dict:
    raw = get_llm_reply(
        f"From the user message, extract lasting facts about the user. Allowed keys: {sorted(KEYS)}. "
        "Ignore temporary things and other people. Reply with one flat JSON object only, {} if there is nothing.\n\n"
        f"User message: {message}",
        fake,
    )
    try:
        data = json.loads(raw[raw.index("{"): raw.rindex("}") + 1])  # models sometimes add text around the JSON
    except ValueError:
        return {}  # a broken reply means "nothing learned", never a crash
    return {k: v for k, v in data.items() if k in KEYS and isinstance(v, str)}


def consolidate(memory: dict, new: dict) -> list[str]:
    """Plain code decides. It changes `memory` and returns what it did, which you should log."""
    actions = []
    for key, value in new.items():
        old = memory.get(key)
        if old is None:
            actions.append(f"ADD {key}={value}")
        elif old.lower() == value.lower():
            actions.append(f"SKIP {key} (already known)")
            continue
        else:
            actions.append(f"UPDATE {key}: {old} -> {value}")
        memory[key] = value
    return actions


CHAT = [  # (message, what the offline fake extracts)
    ("Hi! I live in Pune and I am vegan.", '{"city": "Pune", "diet": "vegan"}'),
    ("As I said, I live in Pune.", '{"city": "Pune"}'),
    ("I am eating a sandwich right now.", "{}"),
    ("I moved to Delhi last week.", '{"city": "Delhi"}'),
    ("My brother lives in Mumbai.", "{}"),
]

if __name__ == "__main__":
    memory: dict[str, str] = {}
    for message, fake in CHAT:
        print(f"{message:36} -> {consolidate(memory, extract(message, fake)) or 'nothing to save'}")
    print("memory:", memory)

# BREAK IT: change memory[key] = value to memory[key] = f"{old}, {value}". The city is now "Pune, Delhi" (and
# "None, ..." for new facts). Appending instead of replacing is how contradictions get into a memory.
