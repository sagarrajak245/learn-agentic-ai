"""
SESSION - the diary of one run, a file with one JSON object per line. Lines are only added, never changed.

  {"message": ...}   what was said, in the format of the chat API
  {"started": id}    a tool call begins NOW. Without this line, we could not know if a call was really tried
  {"tainted": true}  the model has read text from strangers
  {"usage": 1234}    tokens of one call
All facts that must survive a crash are here, and not in variables.
"""
import json
from pathlib import Path

from .models import Call


class Session:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.messages: list[dict] = []
        self.started: set[str] = set()
        self.tainted = False
        self.tokens = 0
        good = []
        text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
        for line in filter(None, text.split("\n")):  # not splitlines(): it also cuts at rare characters inside a text
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                break  # the program died while writing this line, so it is the last one
            self._apply(entry)
            good.append(line + "\n")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(good), encoding="utf-8", newline="\n")

    def _apply(self, entry: dict) -> None:
        if "message" in entry:
            self.messages.append(entry["message"])
        self.started |= {entry["started"]} if "started" in entry else set()
        self.tainted |= "tainted" in entry
        self.tokens += entry.get("usage", 0)

    def _write(self, entry: dict) -> None:
        with self.path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        self._apply(entry)

    def add(self, message: dict) -> None:
        self._write({"message": message})

    def add_result(self, call_id: str, text: str) -> None:
        self.add({"role": "tool", "tool_call_id": call_id, "content": text})

    def add_started(self, call_id: str) -> None:
        self._write({"started": call_id})

    def add_tainted(self) -> None:
        if not self.tainted:
            self._write({"tainted": True})

    def add_usage(self, tokens: int) -> None:
        self._write({"usage": tokens})

    def open_calls(self) -> list[Call]:
        """Tool calls without a result."""
        done = {m["tool_call_id"] for m in self.messages if m["role"] == "tool"}
        return [Call(c["id"], c["function"]["name"], json.loads(c["function"]["arguments"]))
                for m in self.messages for c in m.get("tool_calls", []) if c["id"] not in done]
