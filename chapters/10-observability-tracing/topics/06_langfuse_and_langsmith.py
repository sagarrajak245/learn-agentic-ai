"""
FUNDAMENTALS - Langfuse and LangSmith

You do not have to build a trace store. Both tools save traces, show them as a tree, count tokens and money, and connect
traces with evals and prompts.

  LANGFUSE   open source, as a cloud service or on your own server. Sends data in the OpenTelemetry format
  LANGSMITH  by the makers of LangChain. For LangGraph it only needs settings, no code:
                 LANGSMITH_TRACING=true
                 LANGSMITH_API_KEY=...

Important before you switch one on: from that moment your prompts and answers are sent to another system. Ask who may see
them, in which country they are stored, and for how long. Then mask first (topic 04).

HANDS-ON. This script uses the real Langfuse SDK in two ways:
  * without keys, the spans stay in memory and are printed. Nothing leaves your computer
  * with keys in .env, they are sent. Make a free account at https://cloud.langfuse.com and create a project there:
                 LANGFUSE_PUBLIC_KEY=...
                 LANGFUSE_SECRET_KEY=...
                 LANGFUSE_BASE_URL=https://cloud.langfuse.com

The SDK sends in the background. A short script must call flush() at the end, or the last spans are lost.

Read first:
  - Langfuse, Python SDK: https://langfuse.com/docs/observability/sdk/overview
  - Langfuse with LangChain: https://langfuse.com/integrations/frameworks/langchain
  - LangSmith with LangGraph: https://docs.langchain.com/langsmith/trace-with-langgraph

Run:  python topics/06_langfuse_and_langsmith.py
"""
import os
import re

from langfuse import Langfuse, propagate_attributes
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

import _common  # noqa: F401


def mask(*, data, **_):
    """Called for every input, output and metadata that we give to the SDK, before it is saved. If other libraries also
    send spans through Langfuse, use the parameter mask_otel_spans instead. It sees every span before it is sent."""
    if isinstance(data, str):
        return re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "<email>", data)
    if isinstance(data, dict):
        return {k: mask(data=v) for k, v in data.items()}
    if isinstance(data, list):
        return [mask(data=v) for v in data]
    return data


def shop_agent(langfuse: Langfuse, question: str) -> str:
    with langfuse.start_as_current_observation(name="shop-agent", as_type="agent", input=question) as agent:
        with propagate_attributes(user_id="u-17", session_id="chat-1", tags=["chapter-10"], version="2.4.0"):
            with langfuse.start_as_current_observation(name="get_order", as_type="tool", input="A-100") as t:
                t.update(output="arrives Friday")
            with langfuse.start_as_current_observation(name="answer", as_type="generation", model="big-model") as g:
                answer = "Your box arrives Friday."
                g.update(output=answer, usage_details={"input": 900, "output": 20})
        agent.update(output=answer)
    return answer


if __name__ == "__main__":
    memory = None
    if os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"):
        client = Langfuse(mask=mask)
    else:
        memory = InMemorySpanExporter()
        client = Langfuse(public_key="offline", secret_key="offline", span_exporter=memory, mask=mask)

    print(shop_agent(client, "I am priya@example.com, where is my box?"))
    client.flush()

    if memory is None:
        print("sent to Langfuse. Open your project and look for the trace 'shop-agent'")
    else:
        for span in memory.get_finished_spans():
            print(f"\nspan {span.name}")
            for key, value in sorted(span.attributes.items()):
                print(f"   {key} = {value}")

# BREAK IT: move `with propagate_attributes(...)` away, so that only the agent, tool and generation blocks stay. User and
# session are gone from all spans. The trace exists, but "show me all chats of user u-17" finds nothing.
