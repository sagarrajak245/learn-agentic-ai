"""
HOOKS - places in the loop where other code can look and stop. The loop does not know what a hook does.

Tracing, budget and guardrails are hooks here. You can add one without touching the loop. A hook that wants to end the
run raises Stop. If a hook has a bug, the error ends the program. For a guardrail that is right: no check, no action.
Only the trace catches its own file errors, because a full disk for the logs should not stop the work (topic 07).
"""
import json
import time
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .session import Session

MAX_OUT = 1500  # tokens that one answer may have


class Stop(Exception):
    """The run ends now, for this reason."""

    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(f"{reason}: {detail}")
        self.reason, self.detail = reason, detail


class Hook:
    def before_model(self, view: list[dict]) -> None: ...
    def after_model(self, reply) -> None: ...
    def before_tool(self, name: str, args: dict) -> None: ...
    def after_tool(self, name: str, args: dict, decision: str, text: str) -> None: ...
    def on_end(self, reason: str, steps: int) -> None: ...


class Trace(Hook):
    """Writes one line per event (chapters 9 and 10). The trace is for people, the session is for the program."""

    def __init__(self, path: Path, show: bool = False) -> None:
        self.path, self.show, self.begin = path, show, 0.0

    def write(self, event: str, **facts) -> None:
        line = {"time": round(time.time(), 2), "event": event, **facts}
        try:
            with self.path.open("a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(line, ensure_ascii=False) + "\n")
        except OSError as e:
            print(f"  warning: the trace cannot be written: {e}")
        if self.show:
            print("  " + pretty(line))

    def before_model(self, view: list[dict]) -> None:
        self.begin = time.perf_counter()

    def after_model(self, reply) -> None:
        self.write("model", seconds=round(time.perf_counter() - self.begin, 2), tokens_in=reply.tokens_in,
                   tokens_out=reply.tokens_out, calls=[c.name for c in reply.calls])

    def after_tool(self, name: str, args: dict, decision: str, text: str) -> None:
        self.write("tool", name=name, args=args, decision=decision, result=text[:200])

    def on_end(self, reason: str, steps: int) -> None:
        self.write("end", reason=reason, steps=steps)


def pretty(line: dict) -> str:
    if line["event"] == "model":
        return (f"model  {line['seconds']:5.2f} s  {line['tokens_in']:5} in {line['tokens_out']:4} out  "
                f"-> {', '.join(line['calls']) or 'answer'}")
    if line["event"] == "tool":
        args = ", ".join(f"{k}={str(v)[:40]!r}" for k, v in line["args"].items())
        return f"tool   {line['name']}({args}) [{line['decision']}] {line['result'][:70]!r}"
    return f"end    {line['reason']} after {line['steps']} steps"


class Budget(Hook):
    """Stops BEFORE the call that could be too much (chapter 13). The tokens are in the session, so a restart does not
    give a new budget."""

    def __init__(self, session: "Session", limit: int) -> None:
        self.session, self.limit = session, limit

    def before_model(self, view: list[dict]) -> None:
        from .context import estimate
        if self.session.tokens + estimate(view) + MAX_OUT > self.limit:
            raise Stop("budget", f"{self.session.tokens} of {self.limit} tokens are used, the next call may be too much")


class Marker(Hook):
    """Internal documents carry a marker. If it is in an action or an answer, internal text is leaving (chapter 11).
    It finds copied text only: a model that rewrites the text in its own words is not caught."""

    def __init__(self, marker: str, kinds: dict[str, str]) -> None:
        self.marker, self.kinds = marker.lower(), kinds

    def check(self, text: str) -> None:
        if self.marker in text.lower():
            raise Stop("marker", "internal text was about to leave")

    def before_tool(self, name: str, args: dict) -> None:
        if self.kinds[name] != "read":
            self.check(json.dumps(args, ensure_ascii=False))

    def after_model(self, reply) -> None:
        self.check(reply.text)
