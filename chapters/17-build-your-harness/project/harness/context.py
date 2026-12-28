"""
CONTEXT - what the model sees in this round. The session is the truth, the context is only a VIEW of it.

System text = instructions + memory file. It is read once, at the start. Text that changes in every round at the
beginning would destroy the prompt cache (chapter 13).

If the view gets too long, old results of READ tools are replaced by a short note. Nothing is lost: the model can call
the tool again. Results of WRITE tools stay, because a model that forgets "email sent" may send it a second time.
We remove several at once (down to 60 %), so that the beginning stays the same for some rounds.
"""
import json
from collections.abc import Callable
from pathlib import Path

from .hooks import Stop

NOTE = "[old result removed to save space. Call the tool again if you need it]"


def estimate(messages: list[dict]) -> int:
    """Tokens, a careful guess: 3 characters per token, plus the tool descriptions."""
    return len(json.dumps(messages, ensure_ascii=False)) // 3 + 500


class Context:
    def __init__(self, instructions: str, memory: Path, limit: int, is_read: Callable[[str], bool],
                 keep: int = 2) -> None:
        notes = memory.read_text(encoding="utf-8").strip() if memory.exists() else ""
        self.system = instructions + (f"\n\nYour notes from earlier sessions:\n{notes}" if notes else "")
        self.limit, self.is_read, self.keep = limit, is_read, keep
        self.removed: set[str] = set()

    def build(self, messages: list[dict]) -> list[dict]:
        view = self.view(messages)
        if estimate(view) <= self.limit:
            return view
        names = {c["id"]: c["function"]["name"] for m in messages for c in m.get("tool_calls", [])}
        results = [m["tool_call_id"] for m in messages if m["role"] == "tool"]
        for call_id in results[:-self.keep]:  # oldest first. The newest results are what the model works with
            if self.is_read(names[call_id]):
                self.removed.add(call_id)
                view = self.view(messages)
                if estimate(view) <= self.limit * 0.6:
                    break
        if estimate(view) > self.limit:
            raise Stop("context_full", f"about {estimate(view)} tokens, the limit is {self.limit}")
        return view

    def view(self, messages: list[dict]) -> list[dict]:
        return [{"role": "system", "content": self.system}] + [
            {**m, "content": NOTE} if m.get("tool_call_id") in self.removed else m for m in messages]
