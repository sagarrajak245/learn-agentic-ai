"""
FUNDAMENTALS - Parallel execution (fan-out / fan-in)

Independent work should not wait in line. LangGraph gives you two ways to run things at the same time:

  A) STATIC fan-out - you know the branches at build time.
       START -> joke  \
       START -> poem   --> combine        (combine waits for BOTH because of add_edge([...], "combine"))
     Each branch writes a DIFFERENT state key (or the same key with a reducer).

  B) DYNAMIC fan-out with Send - you only know the number of branches at RUN time (e.g. one worker per
     item in a list). A router returns [Send("worker", payload), ...]; LangGraph makes one worker run per Send.
     This is the "map-reduce" / orchestrator-worker pattern.

Gotchas:
  * Parallel nodes in the same step cannot see each other's output (you hit this in chapter 1).
  * Many workers writing ONE key need a reducer (operator.add) or updates would overwrite each other.
  * Order of results from parallel workers is NOT guaranteed. If order matters, sort afterwards.
  * Real parallel LLM calls = real parallel cost and provider rate limits. Cap concurrency in production.

Read first:
  - Workflows and agents (parallelization, orchestrator-worker): https://docs.langchain.com/oss/python/langgraph/workflows-agents
  - Microsoft, concurrent orchestration: https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns

Run:  python topics/02_parallel_fanout.py
"""
import operator
from typing import Annotated, TypedDict

from _common import get_llm_reply
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

# ---------------------------------------------------------------- A) static fan-out
class StaticState(TypedDict):
    subject: str
    joke: str
    poem: str
    combined: str


def make_joke(s: StaticState) -> dict:
    return {"joke": get_llm_reply(f"One-line joke about {s['subject']}")}


def make_poem(s: StaticState) -> dict:
    return {"poem": get_llm_reply(f"Two-line poem about {s['subject']}")}


def combine(s: StaticState) -> dict:
    return {"combined": f"JOKE: {s['joke']}\nPOEM: {s['poem']}"}


static = StateGraph(StaticState)
static.add_node("make_joke", make_joke)
static.add_node("make_poem", make_poem)
static.add_node("combine", combine)
static.add_edge(START, "make_joke")   # two edges out of START = both start together
static.add_edge(START, "make_poem")
static.add_edge(["make_joke", "make_poem"], "combine")  # list = wait for ALL of them (fan-in / join)
static.add_edge("combine", END)
static_graph = static.compile()


# ---------------------------------------------------------------- B) dynamic fan-out with Send
class MapState(TypedDict):
    cities: list[str]
    facts: Annotated[list[str], operator.add]  # reducer: every worker appends its result
    report: str


class WorkerInput(TypedDict):  # a worker gets ITS OWN small input, not the whole state
    city: str


def fan_out(state: MapState) -> list[Send]:
    # One Send per city -> one parallel worker per city. Could be 2 or 200; decided at run time.
    return [Send("city_worker", {"city": c}) for c in state["cities"]]


def city_worker(inp: WorkerInput) -> dict:
    return {"facts": [f"{inp['city']}: " + get_llm_reply(f"One fun fact about {inp['city']}, max 12 words")]}


def write_report(state: MapState) -> dict:
    return {"report": "\n".join(sorted(state["facts"]))}  # sorted: parallel order is not guaranteed


mapg = StateGraph(MapState)
mapg.add_node("city_worker", city_worker)
mapg.add_node("write_report", write_report)
mapg.add_conditional_edges(START, fan_out, ["city_worker"])  # list of possible targets, for the graph shape
mapg.add_edge("city_worker", "write_report")
mapg.add_edge("write_report", END)
map_graph = mapg.compile()

if __name__ == "__main__":
    print("--- A) static ---")
    print(static_graph.invoke({"subject": "graphs"})["combined"][:300])
    print("\n--- B) Send (one worker per city) ---")
    print(map_graph.invoke({"cities": ["Paris", "Tokyo", "Lagos"], "facts": []})["report"][:400])

# BREAK IT: remove Annotated[..., operator.add] from `facts`. With 3 parallel workers writing the same key and
# no reducer, LangGraph raises InvalidUpdateError (it refuses to guess which one should win). Good failure.
