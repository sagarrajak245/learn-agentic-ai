"""
FUNDAMENTALS - Trace ID, run ID, user ID, tenant ID

A customer writes: "Your bot told me nonsense yesterday." Can you find that one run among 50,000? Only with good IDs.

  TRACE ID    one request from start to end, through all agents and services
  SPAN ID     one step in it. Also called RUN ID (LangSmith) or observation ID (Langfuse)
  PARENT ID   the step that started this step. It turns a list of steps into a tree
  SESSION ID  one conversation with many requests. In LangGraph this is usually the thread_id
  USER ID     who asked. Use your internal id, never an email address or a name
  TENANT ID   which customer company. Needed to answer "is only company X affected?", and to delete their data

Give the trace ID to the user too ("error, reference 7f3a"). Then support can find the run in seconds.

If another service is called, send the trace ID along, or the trace breaks into two pieces. The standard is one HTTP
header:   traceparent: 00-<trace id, 32 hex>-<span id, 16 hex>-01

Read first:
  - W3C trace context: https://www.w3.org/TR/trace-context/
  - Langfuse data model: https://langfuse.com/docs/observability/data-model

Run:  python topics/01_trace_run_user_ids.py
"""
import re
import secrets

import _common  # noqa: F401

SPANS = []


def new_span(name: str, trace_id: str, parent: str | None, **who) -> str:
    span_id = secrets.token_hex(8)
    SPANS.append({"trace": trace_id, "id": span_id, "parent": parent, "name": name, **who})
    return span_id


def shipping_service(headers: dict, who: dict) -> None:
    """Another service. It continues the trace of the caller if it gets the header."""
    found = re.fullmatch(r"00-([0-9a-f]{32})-([0-9a-f]{16})-[0-9a-f]{2}", headers.get("traceparent", ""))
    trace_id, parent = found.groups() if found else (secrets.token_hex(16), None)
    new_span("shipping service", trace_id, parent, **who)


def handle(user: str, tenant: str, session: str) -> str:
    trace_id = secrets.token_hex(16)
    who = {"user": user, "tenant": tenant, "session": session}
    root = new_span("shop agent", trace_id, None, **who)
    tool = new_span("tool track_parcel", trace_id, root, **who)
    shipping_service({"traceparent": f"00-{trace_id}-{tool}-01"}, who)
    return trace_id


def show(trace_id: str, parent: str | None = None, depth: int = 0) -> None:
    for s in SPANS:
        if s["trace"] == trace_id and s["parent"] == parent:
            print("   " * depth + f"{s['name']}  (span {s['id'][:4]})")
            show(trace_id, s["id"], depth + 1)


if __name__ == "__main__":
    first = handle("u-17", "acme", "chat-1")
    handle("u-17", "acme", "chat-1")
    handle("u-99", "globex", "chat-2")
    print(f"trace {first[:8]}...")
    show(first)
    print("requests in session chat-1  :", len({s["trace"] for s in SPANS if s["session"] == "chat-1"}))
    print("requests of company globex  :", len({s["trace"] for s in SPANS if s["tenant"] == "globex"}))
    print("traces for 3 requests       :", len({s["trace"] for s in SPANS}))

# BREAK IT: call shipping_service({}, who) without the header. The first trace ends at the tool, and 3 requests make 6
# traces: the work of the other service is still recorded, but nobody can see where it belongs.
