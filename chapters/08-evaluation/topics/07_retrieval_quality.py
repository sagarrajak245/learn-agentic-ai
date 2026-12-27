"""
FUNDAMENTALS - Retrieval quality

When an agent answers from documents, two things can go wrong: it did not FIND the right text, or it found it and still
answered badly. Measure them separately, because the repairs are different (search vs prompt).

For each question, a person marks which documents are relevant. Then, for the first k results:
  RECALL@k     how many of the relevant documents were found?   Low -> the answer is impossible.
  PRECISION@k  how many of the results are relevant?            Low -> noise in the context (chapter 4).
  MRR          1 / position of the first relevant result, averaged. High -> good ones are at the top.
For agents, start with recall: a model can ignore some noise, but it cannot use what is not there.

Chapter 11 looks at retrieval and grounding in more depth.

Read first:
  - Microsoft, evaluating RAG retrieval: https://learn.microsoft.com/azure/architecture/ai-ml/guide/rag/rag-information-retrieval

Run:  python topics/07_retrieval_quality.py
"""
import _common  # noqa: F401

# question -> (relevant documents, what the search returned in order, was the final answer right?)
RUNS = {
    "How long can I return a box?": ({"returns"}, ["returns", "shipping", "faq"], True),
    "Is the Garden box safe with a nut allergy?": ({"allergy", "garden"}, ["garden", "faq", "shipping"], False),
    "Do you ship to Norway?": ({"shipping"}, ["faq", "returns", "shipping"], False),
    "Can I pay by invoice?": ({"payment"}, ["faq", "shipping", "returns"], False),
}


def recall(relevant: set, found: list, k: int) -> float:
    return len(relevant & set(found[:k])) / len(relevant)


def precision(relevant: set, found: list, k: int) -> float:
    return len(relevant & set(found[:k])) / k


def first_hit(relevant: set, found: list) -> float:
    return next((1 / place for place, doc in enumerate(found, 1) if doc in relevant), 0.0)


def mean(values: list[float]) -> float:
    return sum(values) / len(values)


if __name__ == "__main__":
    for k in (1, 3):
        print(f"k={k}: recall {mean([recall(r, f, k) for r, f, _ in RUNS.values()]):.0%}, "
              f"precision {mean([precision(r, f, k) for r, f, _ in RUNS.values()]):.0%}")
    print(f"MRR: {mean([first_hit(r, f) for r, f, _ in RUNS.values()]):.2f}\n")

    for question, (relevant, found, right) in RUNS.items():
        if right:
            continue
        r = recall(relevant, found, 3)
        cause = "answer step (everything was found)" if r == 1 else f"search (missing: {sorted(relevant - set(found))})"
        print(f"wrong answer: {question}\n   look at the {cause}")

# BREAK IT: put "payment" at the end of the last list and use k=4 in the second loop, recall(relevant, found, 4). The
# blame moves from the search to the answer step, although the search still put the document in the last place.
