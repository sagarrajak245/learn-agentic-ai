"""
FUNDAMENTALS - Putting an LLM inside a node

LangGraph does not care what a node does. A node that calls an LLM is just a function like any other:
read state -> call model -> return the update. The graph supplies structure; the LLM supplies judgment.

Rules of thumb used in production:
  * Keep each LLM node small and single-purpose (classify / extract / draft). Easy to test and to swap models.
  * Write the LLM output into a named state key; do not hide it in a variable.
  * Let plain code decide control flow (routers); use the LLM for language tasks.

Model: Groq, openai/gpt-oss-120b via langchain-groq (set GROQ_API_KEY in .env).
Heads-up (checked in public issue trackers): ChatGroq + gpt-oss has had reported problems with
with_structured_output and some tool_choice settings. Plain text calls like below are fine; we will test
structured output and tools properly in Chapter 6 and fall back to the groq SDK if needed.

Read first:
  - Groq model page: https://console.groq.com/docs/model/openai/gpt-oss-120b
  - LangChain Groq integration: https://docs.langchain.com/oss/python/integrations/chat/groq

Run:  python topics/06_llm_inside_a_node.py
"""
from typing import TypedDict

from _common import get_llm_reply, llm_is_live
from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    review: str
    sentiment: str


def classify_sentiment(state: State) -> dict:
    prompt = (
        "Reply with exactly one word: positive, negative or neutral.\n"
        f"Review: {state['review']}"
    )
    return {"sentiment": get_llm_reply(prompt).strip().lower()}


builder = StateGraph(State)
builder.add_node("classify_sentiment", classify_sentiment)
builder.add_edge(START, "classify_sentiment")
builder.add_edge("classify_sentiment", END)
graph = builder.compile()

if __name__ == "__main__":
    print("LLM live:", llm_is_live())
    print(graph.invoke({"review": "The delivery was late and the box was damaged."}))

# BREAK IT: change the prompt to "Reply with a short paragraph." Then ask yourself: could a router safely
# branch on that output? (No - free text is unreliable for control flow; that is why structured output exists.)
