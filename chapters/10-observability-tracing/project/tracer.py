"""
CHAPTER 10 PROJECT, part 1 - A small tracer for LangChain and LangGraph

LangChain calls these methods at the start and the end of every step. Langfuse and LangSmith work with the same calls,
so after this file you know what they do inside.

Design choices to notice:
  * Every finished step is written at once, one JSON line each. If the program dies, the steps before are not lost.
  * Private data is masked here, in ONE place, before anything is written.
  * Only the root step carries user, tenant, session and version. The others are found through the trace ID.
  * Errors save only the type. Error messages often contain private data.
  * If the tracer fails, LangChain logs a warning and the agent goes on. Tracing must never break the product.
"""
import json
import re
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from langchain_core.callbacks import BaseCallbackHandler

TRACES = Path(__file__).parent / "traces.jsonl"
MAY_BE_SAVED = {"order_id", "query"}  # tool arguments that are never private in our shop
MAX_CHARS = 300


def safe_text(value) -> str:
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "<email>", str(value))
    text = re.sub(r"\+?\d[\d ]{8,}\d", "<number>", text)
    return text if len(text) <= MAX_CHARS else f"{text[:MAX_CHARS]}... ({len(text):,} characters)"


def safe_args(args: dict) -> dict:
    return {k: safe_text(v) if k in MAY_BE_SAVED else "***" for k, v in args.items()}


class FileTracer(BaseCallbackHandler):
    def __init__(self) -> None:
        self.open: dict = {}  # steps that are running now
        self.lock = threading.Lock()  # parallel steps may finish at the same time

    # ---- the two basic operations
    def start(self, kind: str, name: str, run_id, parent_run_id, **facts) -> None:
        parent = self.open.get(parent_run_id)
        self.open[run_id] = {
            "trace": parent["trace"] if parent else run_id.hex, "id": run_id.hex,
            "parent": parent["id"] if parent else None, "kind": kind, "name": name,
            "at": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "begin": time.perf_counter(), "status": "ok", **facts}

    def end(self, run_id, **facts) -> None:
        span = self.open.pop(run_id, None)
        if span is None:
            return
        span["ms"] = round((time.perf_counter() - span.pop("begin")) * 1000, 1)
        span.update(facts)
        with self.lock, TRACES.open("a", encoding="utf-8") as f:
            f.write(json.dumps(span, ensure_ascii=False) + "\n")

    def fail(self, error: BaseException, *, run_id, **_) -> None:
        self.end(run_id, status="error", output=type(error).__name__)

    # ---- graph and nodes
    def on_chain_start(self, serialized, inputs, *, run_id, parent_run_id=None, metadata=None, **kw) -> None:
        facts = {}
        if parent_run_id is None:
            meta = metadata or {}
            facts = {k: meta.get(k) for k in ("user", "tenant", "session", "version")}
            facts["input"] = safe_text(inputs["messages"][-1].content)
        self.start("node" if parent_run_id else "agent", kw.get("name") or "chain", run_id, parent_run_id, **facts)

    def on_chain_end(self, outputs, *, run_id, **kw) -> None:
        is_root = run_id in self.open and self.open[run_id]["parent"] is None
        self.end(run_id, **({"output": safe_text(outputs["messages"][-1].content)} if is_root else {}))

    # ---- model
    def on_chat_model_start(self, serialized, messages, *, run_id, parent_run_id=None, metadata=None, **kw) -> None:
        asked = (metadata or {}).get("ls_model_name", "scripted")
        self.start("model", "chat model", run_id, parent_run_id, asked=asked, messages=len(messages[0]))

    def on_llm_end(self, response, *, run_id, **kw) -> None:
        message = response.generations[0][0].message
        usage, meta = message.usage_metadata or {}, message.response_metadata
        calls = [f"{c['name']}({safe_args(c['args'])})" for c in message.tool_calls]
        self.end(run_id, output=" ".join(calls) or safe_text(message.content), answered=meta.get("model_name"),
                 stopped=meta.get("finish_reason"), tokens_in=usage.get("input_tokens", 0),
                 tokens_out=usage.get("output_tokens", 0))

    # ---- tools
    def on_tool_start(self, serialized, input_str, *, run_id, parent_run_id=None, inputs=None, **kw) -> None:
        name = (serialized or {}).get("name") or kw.get("name") or "tool"
        self.start("tool", name, run_id, parent_run_id, input=safe_args(inputs or {}))

    def on_tool_end(self, output, *, run_id, **kw) -> None:
        text = str(getattr(output, "content", output))
        status = "error" if text.startswith("ERROR") else "ok" if text.strip() else "empty"
        self.end(run_id, status=status, output=safe_text(text))

    on_chain_error = on_llm_error = on_tool_error = fail
