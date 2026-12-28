"""
FUNDAMENTALS - Memory files: a small index, and details on demand

A new session starts with an empty head. The simplest memory is a folder with text files (chapter 5 has the theory):
  MEMORY.md     the index. One short line per topic. It is loaded in EVERY session, so it must stay small
  prices.md     details. The agent reads them with a normal tool, and only when it needs them
This is called progressive disclosure. The same idea works for long instructions ("skills"): the name and one sentence
are always there, the full text comes on demand.

Two rules:
  * memory is text, not a law. A model can ignore it. What must never happen belongs into the permissions
  * who can write? If a letter from a stranger can bring the agent to save a "fact", the attack works in every later
    session too. In the project, `remember` always needs a person

Read first:
  - OpenAI, harness engineering ("table of contents", not "encyclopedia"):
    https://openai.com/index/harness-engineering/
  - Claude Code, memory: https://code.claude.com/docs/en/memory

Run:  python topics/06_memory_files.py
"""
import tempfile
from pathlib import Path

import _common  # noqa: F401

DETAILS = {
    "prices.md": ("how prices are made", "Purchase price times 2.2, then round to 10 cents. " * 12),
    "customers.md": ("wishes of regular customers", "Priya: no palm oil. Tom: invoice by email. " * 12),
    "suppliers.md": ("who delivers what", "Best Nuts: almonds, every Tuesday. " * 12),
}


def tokens(text: str) -> int:
    return len(text) // 4


def write_memory(folder: Path) -> None:
    for name, (_, text) in DETAILS.items():
        (folder / name).write_text(text, encoding="utf-8")
    index = "\n".join(f"- {name}: {about}" for name, (about, _) in DETAILS.items())
    (folder / "MEMORY.md").write_text(index, encoding="utf-8")


def start_session(folder: Path, everything: bool) -> str:
    """The system text at the start of a session."""
    files = sorted(folder.glob("*.md")) if everything else [folder / "MEMORY.md"]
    return "You are the assistant of a snack shop.\n" + "\n".join(f.read_text(encoding="utf-8") for f in files)


def scripted_model(system: str, question: str) -> str | None:
    """Looks into the index and chooses a file. A real model does this with the read_file tool."""
    words = [w for w in question.lower().split() if len(w) > 4]
    return next((line[2:].split(":")[0] for line in system.splitlines()
                 if line.startswith("- ") and any(w in line for w in words)), None)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        write_memory(folder)
        full, small = start_session(folder, everything=True), start_session(folder, everything=False)
        print(f"load everything: {tokens(full)} tokens in every round. Only the index: {tokens(small)} tokens")
        for question in ("What are the wishes of Priya?", "Who delivers almonds?", "Good morning!"):
            file = scripted_model(small, question)
            cost = tokens(small) + (tokens((folder / file).read_text(encoding="utf-8")) if file else 0)
            print(f"{question:30} opens {str(file):13} -> {cost} tokens")

# BREAK IT: change the sentence "who delivers what" to "various". The details are still there, but nobody finds them.
# In an index, the description is the important part.
