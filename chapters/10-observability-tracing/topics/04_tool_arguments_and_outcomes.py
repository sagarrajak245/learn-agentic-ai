"""
FUNDAMENTALS - Tool arguments and outcomes

Most agent bugs become clear when you see WHAT the tool was asked and WHAT it answered. So record for every tool call:
the arguments, the result (or its beginning), the status, and the duration.

But arguments and results are full of private data. A trace store is one more database that can be stolen, and often
more people can read it than the real one. Therefore:
  * MASK before saving. Removing it later means that it was there. Mask in the tracer, not in every tool.
  * An ALLOW LIST is safer than a deny list: name the fields that may be saved, and mask all the others.
  * CUT long results, and save the full length. "4 of 90,000 characters" is an important hint.
  * Delete traces after some time, for example 30 days.

Read first:
  - Langfuse, masking: https://langfuse.com/docs/observability/features/masking

Run:  python topics/04_tool_arguments_and_outcomes.py
"""
import re

import _common  # noqa: F401

MAY_BE_SAVED = {"order_id", "query", "euros"}  # fields that are never private in our shop
MAX_CHARS = 60


def safe_args(args: dict) -> dict:
    return {k: v if k in MAY_BE_SAVED else "***" for k, v in args.items()}


def safe_text(text: str) -> str:
    """For free text, only patterns are possible. They never find everything (a name, for example)."""
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "<email>", text)
    text = re.sub(r"\+?\d[\d ]{8,}\d", "<number>", text)
    return text if len(text) <= MAX_CHARS else f"{text[:MAX_CHARS]}... ({len(text):,} characters)"


def traced(tool, trace: list, **args):
    span = {"tool": tool.__name__, "args": safe_args(args), "status": "ok"}
    trace.append(span)  # before the call, so a crash is visible too
    try:
        result = tool(**args)
        span["result"] = safe_text(str(result))
        if result in ("", [], None):
            span["status"] = "empty"
        return result
    except Exception as e:
        span["status"], span["result"] = "error", type(e).__name__
        raise


def change_address(order_id: str, email: str, street: str) -> str:
    return f"{order_id} goes to a new address, confirmation sent to {email}"


def search_docs(query: str) -> str:
    return "" if "refnd" in query else "Returns are possible within 30 days. " * 400


def refund(order_id: str, euros: float) -> str:
    raise PermissionError(f"user priya@example.com may not refund {order_id}")


if __name__ == "__main__":
    trace: list[dict] = []
    traced(change_address, trace, order_id="A-100", email="priya@example.com", street="Main Road 5")
    traced(search_docs, trace, query="refund rules")
    traced(search_docs, trace, query="refnd rules")
    try:
        traced(refund, trace, order_id="A-100", euros=40)
    except PermissionError:
        pass
    for s in trace:
        print(f"{s['status']:6} {s['tool']}({', '.join(f'{k}={v}' for k, v in s['args'].items())})\n       {s['result']}")

# BREAK IT: save the message of the error instead of its type: span["result"] = str(e). The email address is in your
# trace store now. Error messages are the most forgotten place for private data.
