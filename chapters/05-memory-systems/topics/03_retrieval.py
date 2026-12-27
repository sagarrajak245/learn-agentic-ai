"""
FUNDAMENTALS - Retrieval: choosing which memories to load

With 5 memories, load them all. With 5,000 you must choose, and a wrong memory is worse than none. Three ways:
  1. BY KEY      - you know exactly what you want: get(folder, "language"). Fast and exact. Prefer it.
  2. BY FILTER   - all items with a field value: search(folder, filter={"kind": "complaint"}).
  3. BY MEANING  - semantic search: turn texts into vectors (EMBEDDINGS) and take the closest ones.

Search by meaning ALWAYS returns something, even when nothing fits. It gives you the closest items, not the
relevant ones. So use a minimum score and a small limit. Find the score by testing on your own data.

The embedding here is a toy that counts words from three topics, so the script needs no download and you can read
the vectors. Swap `toy_embedding` for a real embedding model and the rest stays the same.

Read first:
  - LangGraph, memory (semantic search): https://docs.langchain.com/oss/python/langgraph/memory

Run:  python topics/03_retrieval.py
"""
import logging

from langgraph.store.memory import InMemoryStore

import _common  # noqa: F401

logging.getLogger("langgraph.store.memory").setLevel(logging.ERROR)  # hides a "numpy would be faster" note

TOPICS = [
    {"nuts", "allergic", "vegan", "eat", "snack", "food"},           # food
    {"parcel", "driver", "delivery", "neighbour", "late", "ship"},   # delivery
    {"card", "invoice", "pay", "refund", "bank"},                    # money
]


def toy_embedding(texts: list[str]) -> list[list[float]]:
    """One number per topic: how many of its words are in the text. The 0.1 avoids an all-zero vector."""
    return [[0.1 + len(topic & set(t.lower().replace("?", "").split())) for topic in TOPICS] for t in texts]


store = InMemoryStore(index={"dims": 3, "embed": toy_embedding, "fields": ["text"]})
FOLDER = ("users", "priya", "memories")
for key, kind, text in [
    ("m1", "fact", "allergic to nuts"),
    ("m2", "fact", "the driver may use the neighbour"),
    ("m3", "complaint", "invoice was wrong in May"),
    ("m4", "complaint", "parcel came late in June"),
]:
    store.put(FOLDER, key, {"kind": kind, "text": text})


def recall(question: str, min_score: float = 0.8, limit: int = 2) -> list[str]:
    hits = store.search(FOLDER, query=question, limit=limit)
    return [f"{h.value['text']} ({h.score:.2f})" for h in hits if h.score >= min_score]


if __name__ == "__main__":
    print("by key    :", store.get(FOLDER, "m1").value["text"])
    print("by filter :", [i.value["text"] for i in store.search(FOLDER, filter={"kind": "complaint"})])
    # No word in common with "allergic to nuts", but the same topic. Keyword search would find nothing.
    print("by meaning:", recall("which snack can I eat?"))
    print("off topic :", recall("what is the weather?"))

# BREAK IT: call recall("what is the weather?", min_score=0). Now you get two memories about something else, and
# in a real agent they would go straight into the prompt.
