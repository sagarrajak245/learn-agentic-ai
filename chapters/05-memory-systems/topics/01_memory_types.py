"""
FUNDAMENTALS - The kinds of memory

A model remembers nothing between calls. "Memory" is data that YOUR code saves and puts back into the context.
Two questions sort all the names you will read:

How long does it live?
  * WORKING    - the context of the current call (chapter 4)
  * SHORT-TERM - one conversation: the graph state, saved per thread by the checkpointer (chapter 3)
  * LONG-TERM  - across conversations: saved per user in a STORE (this chapter)

What is in it? (long-term memory has three kinds)
  * SEMANTIC   - facts:        "Priya is allergic to nuts"
  * EPISODIC   - past events:  "last time, resending the invoice solved it"
  * PROCEDURAL - how to work:  "greet by first name, never offer more than 10% off"

They need different handling. Facts get replaced, events pile up and need search, procedures change how the
agent behaves and so should be changed by people, or at least reviewed by them.

Read first:
  - LangChain, memory overview: https://docs.langchain.com/oss/python/concepts/memory

Run:  python topics/01_memory_types.py
"""
import _common  # noqa: F401  (sets the console to UTF-8)

# Long-term memory, one box per kind.
semantic = {"name": "Priya", "allergy": "nuts"}
episodic = [
    {"problem": "invoice never arrived", "what_worked": "resent it to her work email"},
    {"problem": "box was damaged", "what_worked": "sent a replacement the same day"},
]
procedural = "Greet by first name. Never offer more than 10% off."

# Short-term memory: only this conversation.
thread = ["user: hi", "assistant: Hello!"]


def working_memory(question: str) -> str:
    """Take what this call needs from each box. The result is all the model will ever see."""
    # Events: only the ones that look like today's problem. (Real search comes in topic 03.)
    similar = [e for e in episodic if any(w in question.lower() for w in e["problem"].split() if len(w) > 4)]
    return "\n".join([
        f"RULES (procedural): {procedural}",
        f"FACTS (semantic): {semantic}",
        f"SIMILAR CASES (episodic): {similar}",
        f"THIS CHAT (short-term): {thread}",
        f"QUESTION: {question}",
    ])


if __name__ == "__main__":
    print(working_memory("My invoice is missing again"))

    # A fact is REPLACED, an event is ADDED. Mixing these up is a common mistake.
    semantic["allergy"] = "nuts and sesame"
    episodic.append({"problem": "invoice missing again", "what_worked": "fixed a typo in her email"})
    print("\nfacts:", semantic, "| number of past cases:", len(episodic))

# BREAK IT: ask "Where is my parcel?" instead. No past case matches, so SIMILAR CASES is empty. That is right:
# an unrelated memory in the context is noise, and noise costs quality.
