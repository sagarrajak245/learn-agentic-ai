"""
FUNDAMENTALS - Agent and node names

A trace is read by people. "RunnableSequence > RunnableLambda > ChatModel" tells you nothing. Good names say what the
step is for, and they stay the same, so you can filter and count by them.

  good:  shop-agent > classify > choose_department
  bad:   lambda, agent_2, step
  bad:   "refund for order A-100"     every run gets another name, and you cannot count anything. Ids belong in metadata

In LangChain and LangGraph, a CALLBACK HANDLER is told about the start and end of every step. All tracing tools use it,
Langfuse and LangSmith too. You give the handler once, when you call the graph, and all steps inside are reported:
  config = {"callbacks": [handler], "run_name": "shop-agent", "metadata": {...}, "tags": [...]}

Record the VERSION of your app and prompt in the metadata too. The first question after a bad day is always
"since which version?".

Read first:
  - LangGraph, observability: https://docs.langchain.com/oss/python/langgraph/observability

Run:  python topics/02_agent_and_node_names.py
"""
from typing import TypedDict

from langchain_core.callbacks import BaseCallbackHandler
from langgraph.graph import END, START, StateGraph

import _common  # noqa: F401


class State(TypedDict):
    question: str
    answer: str


class PrintNames(BaseCallbackHandler):
    """The smallest possible tracer: it only prints the names, with the right indentation."""

    def __init__(self) -> None:
        self.depth: dict = {}

    def on_chain_start(self, serialized, inputs, *, run_id, parent_run_id=None, metadata=None, **kwargs) -> None:
        depth = self.depth.get(parent_run_id, -1) + 1
        self.depth[run_id] = depth
        version = f"   metadata: {metadata.get('app_version')}" if depth == 0 else ""
        print("   " * depth + f"{kwargs.get('name')}{version}")


def build(names: tuple[str, str]):
    graph = StateGraph(State)
    graph.add_node(names[0], lambda s: {"question": s["question"].lower()})
    graph.add_node(names[1], lambda s: {"answer": "It arrives Friday."})
    graph.add_edge(START, names[0])
    graph.add_edge(names[0], names[1])
    graph.add_edge(names[1], END)
    return graph.compile()


if __name__ == "__main__":
    question = {"question": "Where is my box?", "answer": ""}
    print("without care:")
    build(("node_1", "node_2")).invoke(question, {"callbacks": [PrintNames()]})
    print("\nwith good names:")
    config = {"callbacks": [PrintNames()], "run_name": "shop-agent", "metadata": {"app_version": "2.4.0"}}
    build(("clean_question", "write_answer")).invoke(question, config)

# BREAK IT: remove "callbacks" from config. The graph works as before, and you see nothing. Tracing that is switched off
# never gives an error, so check regularly that new traces arrive.
