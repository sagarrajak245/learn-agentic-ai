"""
CHAPTER 2 PROJECT - "Research brief" graph

Combines the patterns from topics/ 01-07 in one workflow:

  planner ........... PLANNING   : turns a question into 3 sub-questions (topic 05)
  researcher x N .... PARALLEL   : one worker per sub-question, run at the same time via Send (topic 02)
  writer ............ synthesises the findings into one brief
  evaluator ......... EVALUATOR-OPTIMIZER: checks the brief; on fail the writer retries with feedback (topic 04)
  progress events ... STREAMING  : every stage reports progress with get_stream_writer (topic 07)

        START -> planner --Send--> researcher (x3, parallel) --> writer --> evaluator --pass/cap--> END
                                                                   ^             |
                                                                   +---- fail ---+

Design choices to notice:
  * `findings` has a reducer (operator.add) because 3 workers write it at once.
  * Findings are SORTED before writing - parallel completion order is random.
  * The evaluator rule is deterministic (brief needs a "SUMMARY:" line). The first draft is not told about it,
    so you can watch one revision happen.
  * The final state records `passed` - "the loop ended" and "the answer is good" are different facts.
  * Caps everywhere: max 3 sub-questions, max 2 revisions.

Run:  python project/research_brief.py            (fake replies if GROQ_API_KEY is empty, else Groq)
"""
import operator
import os
import re
import sys
from pathlib import Path
from typing import Annotated, Literal, TypedDict

from dotenv import load_dotenv
from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
load_dotenv(Path(__file__).resolve().parents[3] / ".env")

MAX_SUBQUESTIONS = 3
MAX_REVISIONS = 2
FALLBACK_SUBQS = ["What is it?", "Why does it matter?", "What are the risks?"]


def ask(prompt: str, fake: str) -> str:
    """Groq if a key is set, otherwise the canned `fake` text."""
    if not os.getenv("GROQ_API_KEY"):
        return fake
    from langchain_groq import ChatGroq

    llm = ChatGroq(model=os.getenv("LLM_MODEL", "openai/gpt-oss-120b"), temperature=0)
    return llm.invoke(prompt).content.strip()


# ---------------------------------------------------------------- STATE
class BriefState(TypedDict):
    question: str
    sub_questions: list[str]
    findings: Annotated[list[str], operator.add]   # reducer: parallel workers all append
    brief: str
    feedback: str                                   # empty = evaluator is happy
    revisions: int
    passed: bool


class WorkerInput(TypedDict):                       # each parallel worker gets only its own sub-question
    sub_question: str


# ---------------------------------------------------------------- NODES
def planner(state: BriefState) -> dict:
    get_stream_writer()({"stage": "planner", "msg": "splitting the question"})
    raw = ask(
        f"Split this into {MAX_SUBQUESTIONS} short sub-questions, one per line, numbered, no extra text: {state['question']}",
        "",
    )
    # Defensive parse (same idea as topic 05): numbered lines only, stripped, capped, with a fallback.
    subs = [re.sub(r"^\s*\d+[.)]\s*", "", ln).strip() for ln in raw.splitlines() if re.match(r"^\s*\d+[.)]", ln)]
    return {"sub_questions": subs[:MAX_SUBQUESTIONS] or FALLBACK_SUBQS}


def fan_out(state: BriefState) -> list[Send]:
    return [Send("researcher", {"sub_question": q}) for q in state["sub_questions"]]


def researcher(inp: WorkerInput) -> dict:
    q = inp["sub_question"]
    answer = ask(f"Answer in at most 25 words: {q}", f"(fake answer about '{q}')")
    get_stream_writer()({"stage": "researcher", "msg": f"done: {q}"})
    return {"findings": [f"{q} -> {answer}"]}


def writer(state: BriefState) -> dict:
    get_stream_writer()({"stage": "writer", "msg": f"draft #{state['revisions'] + 1}"})
    notes = "\n".join(sorted(state["findings"]))      # sorted: parallel order is not guaranteed
    fix = f"\nFix this from the last review: {state['feedback']}" if state["feedback"] else ""
    fake = "- " + notes.replace("\n", "\n- ")
    if state["feedback"]:
        fake = "SUMMARY: short fake summary.\n" + fake
    brief = ask(f"Write a short bullet-point brief answering '{state['question']}' from these notes:\n{notes}{fix}", fake)
    return {"brief": brief, "revisions": state["revisions"] + 1}


def evaluator(state: BriefState) -> dict:
    ok = any(line.strip().upper().startswith("SUMMARY:") for line in state["brief"].splitlines())
    get_stream_writer()({"stage": "evaluator", "msg": "PASS" if ok else "FAIL - needs a SUMMARY: line"})
    return {
        "passed": ok,
        "feedback": "" if ok else "Start with one line beginning exactly with 'SUMMARY:'.",
    }


def after_eval(state: BriefState) -> Literal["writer", "__end__"]:
    if state["passed"] or state["revisions"] > MAX_REVISIONS:   # exit 1: good; exit 2: out of retries
        return END
    return "writer"


# ---------------------------------------------------------------- WIRING
builder = StateGraph(BriefState)
builder.add_node("planner", planner)
builder.add_node("researcher", researcher)
builder.add_node("writer", writer)
builder.add_node("evaluator", evaluator)
builder.add_edge(START, "planner")
builder.add_conditional_edges("planner", fan_out, ["researcher"])  # dynamic parallel fan-out
builder.add_edge("researcher", "writer")                           # fan-in: writer runs after ALL workers
builder.add_edge("writer", "evaluator")
builder.add_conditional_edges("evaluator", after_eval)
graph = builder.compile()


if __name__ == "__main__":
    init: BriefState = {
        "question": "Should a startup use LangGraph for its customer-support agent?",
        "sub_questions": [], "findings": [], "brief": "", "feedback": "", "revisions": 0, "passed": False,
    }
    final = init
    # "custom" = our progress events, "values" = full state (last one is the final state).
    for mode, chunk in graph.stream(init, stream_mode=["custom", "values"]):
        if mode == "custom":
            print(f"  [{chunk['stage']:10}] {chunk['msg']}")
        else:
            final = chunk
    print("\npassed   :", final["passed"], f"(after {final['revisions']} draft(s))")
    print("brief    :\n" + final["brief"])

# EXTENSIONS: (1) run the researchers as a subgraph with its own retry (topic 06);
# (2) swap the rule evaluator for an LLM judge; (3) pause before writing for human approval (Chapter 3).
