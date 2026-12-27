"""
FUNDAMENTALS - Evaluator-optimizer (generate -> judge -> improve)

Two roles in a loop:
  GENERATOR  writes an attempt (and, on retries, sees the critique).
  EVALUATOR  grades it and returns pass/fail plus a reason. Fail -> back to the generator WITH the reason.

Works when (1) you can state clear acceptance criteria and (2) a second look really improves the result
(writing, code, translations). It multiplies LLM calls, so always cap the attempts.

Good evaluators are narrow: "is it under 8 words? does it mention the product?" beats "is it good?".
Live (GROQ_API_KEY set): an LLM is the judge ("LLM-as-a-judge" - formalised in Chapter 8).
Offline: a simple rule is the judge, so the loop is still observable.

Read first:
  - Workflows and agents (evaluator-optimizer): https://docs.langchain.com/oss/python/langgraph/workflows-agents
  - Anthropic, evaluator-optimizer: https://www.anthropic.com/engineering/building-effective-agents

Run:  python topics/04_evaluator_optimizer.py
"""
from typing import Literal, TypedDict

from _common import get_llm_reply, llm_is_live
from langgraph.graph import END, START, StateGraph

MAX_ATTEMPTS = 3
RULES = "max 8 words, must contain the word 'AgentKit'"


class State(TypedDict):
    attempts: int
    tagline: str
    critique: str  # empty = accepted


def generate(state: State) -> dict:
    fix = f" Your last try was rejected: {state['critique']}" if state["critique"] else ""
    fake = ("AgentKit helps every team ship reliable agents to production quickly and safely"
            if not state["critique"] else "AgentKit: agents that ship")
    text = get_llm_reply(f"Write a tagline for a product called AgentKit. Rules: {RULES}.{fix} Output only the tagline.")
    if not llm_is_live():
        text = fake
    return {"tagline": text.strip().strip('"'), "attempts": state["attempts"] + 1}


def evaluate(state: State) -> dict:
    t = state["tagline"]
    if llm_is_live():
        verdict = get_llm_reply(f"Rules: {RULES}.\nTagline: {t}\nReply 'PASS' or 'FAIL: <short reason>'.")
        return {"critique": "" if verdict.strip().upper().startswith("PASS") else verdict.strip()}
    problems = []
    if len(t.split()) > 8:
        problems.append("too long")
    if "AgentKit" not in t:
        problems.append("missing product name")
    return {"critique": ", ".join(problems)}


def next_step(state: State) -> Literal["generate", "__end__"]:
    if not state["critique"] or state["attempts"] >= MAX_ATTEMPTS:
        return END
    return "generate"


builder = StateGraph(State)
builder.add_node("generate", generate)
builder.add_node("evaluate", evaluate)
builder.add_edge(START, "generate")
builder.add_edge("generate", "evaluate")
builder.add_conditional_edges("evaluate", next_step)
graph = builder.compile()

if __name__ == "__main__":
    for update in graph.stream({"attempts": 0, "tagline": "", "critique": ""}, stream_mode="updates"):
        print(update)

# BREAK IT: set MAX_ATTEMPTS = 1. What does the user get when the first try fails? ("Done" does not mean
# "good" - production code should record whether the final answer passed, not just that the loop ended.)
