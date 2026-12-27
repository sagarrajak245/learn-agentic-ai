"""
FUNDAMENTALS - Loops and cost explosions

Two polite agents can talk forever: "Please review." "Looks good, small change?" "Changed, please review."... Nobody is
wrong and nobody stops. Each round also sends the longer history again, so the cost grows faster than the rounds.

You need several brakes, because each one catches a different problem:
  1. STEP LIMIT       a maximum number of messages in total
  2. SHARED BUDGET    ONE budget for the whole job. A limit per agent does not help: 5 agents x 5 helpers x 10
                      calls is 250 calls, and every single agent was within its limit.
  3. NO-PROGRESS STOP the same state appears again, so another round will not help
  4. DEPTH LIMIT      an agent started by an agent may not start more agents
Decide BEFORE what happens when a brake is used: return the best result so far, and say why you stopped.

Read first:
  - Anthropic, multi-agent research system (effort rules): https://www.anthropic.com/engineering/multi-agent-research-system

Run:  python topics/06_loops_and_cost.py
"""
import _common  # noqa: F401


class Stop(Exception):
    pass


class Budget:
    """One object for the whole job. Every agent has to pay here BEFORE it calls a model."""

    def __init__(self, tokens: int) -> None:
        self.left = tokens

    def pay(self, tokens: int) -> None:
        if tokens > self.left:
            raise Stop(f"budget: needs {tokens}, only {self.left} left")
        self.left -= tokens


def writer(draft: str) -> str:
    return draft.replace("colour", "color")  # writes American English


def reviewer(draft: str) -> str:
    return draft.replace("color", "colour")  # wants British English. They will never agree.


def discuss(max_steps: int = 100, budget: int = 10**9, stop_if_repeated: bool = False) -> tuple[int, int, str]:
    draft, history_tokens, spent, rounds, seen = "The color is nice.", 200, 0, 0, set()
    wallet = Budget(budget)
    try:
        for step in range(1, max_steps + 1):
            wallet.pay(history_tokens)
            spent += history_tokens
            rounds += 1
            history_tokens += 100  # every message makes the next call more expensive
            agent = reviewer if step % 2 else writer
            draft = agent(draft)
            if stop_if_repeated and (agent.__name__, draft) in seen:
                raise Stop("no progress: we had exactly this before")
            seen.add((agent.__name__, draft))
        return rounds, spent, "step limit"
    except Stop as e:
        return rounds, spent, str(e)


def fan_out(depth: int, helpers: int = 5) -> int:
    """Number of agents if every agent starts 5 helpers, `depth` levels deep."""
    return 1 + (helpers * fan_out(depth - 1, helpers) if depth else 0)


if __name__ == "__main__":
    print("brake            | rounds | tokens  | reason")
    for name, options in [
        ("100 steps", {}),
        ("10 steps", {"max_steps": 10}),
        ("budget 3000", {"budget": 3000}),
        ("no progress", {"stop_if_repeated": True}),
    ]:
        rounds, spent, reason = discuss(**options)
        print(f"{name:16} | {rounds:6} | {spent:7,} | {reason}")
    print("\nagents that start 5 helpers each:", {f"{d} levels": fan_out(d) for d in (1, 2, 3, 4)})

# BREAK IT: let the writer add a "!" at the end every time (return ... + "!"). The draft is now always new, so the
# no-progress brake never fires and it runs for all 100 steps. That is why one brake is not enough.
