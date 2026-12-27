"""
FUNDAMENTALS - One agent or many?

A multi-agent system is several LLM loops, each with its OWN context, prompt and tools, that work on one goal.
Start with one agent. More agents mean more calls, more ways to misunderstand each other, and harder debugging.

Good reasons to split:
  * CONTEXT     - a subtask reads a lot, but only a short result matters (research, searching a code base)
  * PARALLEL    - subtasks are really independent, and time matters
  * PERMISSIONS - one part may see data or use tools that another part must not
  * OWNERSHIP   - different teams build and release their parts
Bad reasons: "a planner, a writer and a critic sound professional". A role can also be a step in ONE agent, or a node
in a workflow (chapter 2).

This script compares the input tokens of both designs for reading documents:
  one agent - every new call sends all documents read so far again
  a team    - each worker reads one document in its own context and reports a short summary to a lead

Anthropic measured the other side for its research system: about 15 times the tokens of a normal chat.

Read first:
  - Anthropic, multi-agent research system: https://www.anthropic.com/engineering/multi-agent-research-system
  - Cognition, don't build multi-agents: https://cognition.com/blog/dont-build-multi-agents

Run:  python topics/01_one_agent_or_many.py
"""
import _common  # noqa: F401

PROMPT = 500   # instructions and tool definitions, paid on every call
SUMMARY = 100  # what a worker reports to the lead


def one_agent(docs: int, size: int) -> int:
    """One call to start, then one call after each document. The context grows every time."""
    return sum(PROMPT + read * size for read in range(docs + 1))


def team(docs: int, size: int) -> int:
    worker = PROMPT + (PROMPT + size)                # call 1: decide to open the document, call 2: read it
    lead = PROMPT + (PROMPT + docs * SUMMARY)        # call 1: plan, call 2: combine the summaries
    return docs * worker + lead


if __name__ == "__main__":
    print("documents x size | one agent |    team | cheaper")
    for docs, size in [(2, 300), (4, 500), (10, 500), (10, 3000)]:
        a, b = one_agent(docs, size), team(docs, size)
        cheaper = "about equal" if abs(a - b) < 0.1 * a else "one agent" if a < b else "team"
        print(f"{docs:9} x {size:4} | {a:9,} | {b:7,} | {cheaper}")
    # Small task: the team is overhead. Large reading task: separate contexts win.
    # Not counted: prompt caching makes the single agent cheaper than shown, and a summary can lose the one detail
    # that mattered. Token cost is only one side of the decision.

# BREAK IT: set SUMMARY = 3000, so workers send back everything they read. The third row now goes to
# the single agent, and in the last row the team's lead shrinks from 4x to about 2.4x. The short report is the trick.
