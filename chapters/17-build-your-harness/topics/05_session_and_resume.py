"""
FUNDAMENTALS - The session file, and what to do after a crash

Save every message in a file at once, one JSON object per line. Then a session can be continued, copied and debugged.
After a crash, one thing is special: the last message may be a tool call WITHOUT a result. The API of most providers
refuses such a history. What do you write as the result?
  * run it again?       wrong for an email: it may go out twice
  * "it failed"?        a lie, maybe it worked
  * "done"?             a lie too
The honest answer needs one more line in the file: "started". It is written directly before the tool runs.
  no "started"          -> NOT DONE, the model can call it again
  "started", reading    -> call it again
  "started", writing    -> UNKNOWN. Look first
(If the tool has an idempotency key, chapter 14, you can simply repeat it. Then you do not need to look.)

Read first:
  - Anthropic, harnesses for long-running agents:
    https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents

Run:  python topics/05_session_and_resume.py
"""
import json
import tempfile
from pathlib import Path

import _common  # noqa: F401

KIND = {"read_file": "read", "send_email": "write"}
OUTBOX: list[str] = []  # the world outside. It does not forget when our program dies


def save(file: Path, **entry) -> None:
    with file.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def work(file: Path, call_id: int, tool: str, dies: str) -> None:
    """One tool call. `dies` says where the program is killed."""
    save(file, call=call_id, tool=tool)
    if dies == "before":
        return
    save(file, started=call_id)
    if tool == "send_email":
        OUTBOX.append("Dear Priya ...")
    if dies == "after":
        return
    save(file, result=call_id, text="ok")


def load(file: Path) -> list[dict]:
    entries = []
    for line in file.read_text(encoding="utf-8").split("\n"):
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:  # empty, or only half written when the program died
            break
    return entries


def repair(file: Path) -> str:
    entries = load(file)
    started = {e["started"] for e in entries if "started" in e}
    finished = {e["result"] for e in entries if "result" in e}
    text = "nothing to repair"
    for e in entries:
        if "call" in e and e["call"] not in finished:
            if e["call"] not in started:
                text = "NOT DONE, call it again if you need it"
            elif KIND[e["tool"]] == "read":
                text = "stopped, call it again if you need it"
            else:
                text = "UNKNOWN, it may be done. Look before you repeat it"
            save(file, result=e["call"], text=text)
    return text


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        for number, (tool, dies) in enumerate([("send_email", "never"), ("send_email", "before"),
                                               ("send_email", "after"), ("read_file", "after")]):
            file = Path(folder) / f"{number}.jsonl"
            OUTBOX.clear()
            work(file, 1, tool, dies)
            print(f"{tool:10} dies: {dies:6} | emails really sent: {len(OUTBOX)} | the model reads: {repair(file)}")

# BREAK IT: in work(), move save(file, started=call_id) to the end, below `if dies == "after": return`. In line 3 the
# email is sent, and the model reads NOT DONE. It will send it again.
