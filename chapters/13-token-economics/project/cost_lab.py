"""
CHAPTER 13 PROJECT, part 2 - The cost lab

The same 500 support tasks with six strategies. For each one: what do the tokens cost, how many tasks are solved, and what
does it cost in total, if a person must repair the rest?

Every task has three LLM calls: classify, choose a tool, answer. All of them go through BudgetedLLM, so budget and ledger
are real. Only the model is simulated: its token and quality numbers are INVENTED. With your own agent, take the tokens
from your traces (chapter 9) and the quality from your evals (chapter 8).

Run:
  python project/cost_lab.py                       all strategies, then the ledger of the best one (no key needed)
  python project/cost_lab.py --repair 0.02         what if a repair costs only 2 cents?
  python project/cost_lab.py --ask "Where is my order?"      one real call on Groq, with budget and ledger
"""
import argparse
import os
import random
import sys
from dataclasses import dataclass, replace
from pathlib import Path

from dotenv import load_dotenv

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
load_dotenv(Path(__file__).resolve().parents[3] / ".env")

from budgeted_llm import BudgetedLLM, BudgetExceeded, NotSent, Usage, groq_call  # noqa: E402

BIG, SMALL = "openai/gpt-oss-120b", "openai/gpt-oss-20b"
TASKS = 500
RIGHT = {(SMALL, "easy"): 0.98, (SMALL, "hard"): 0.55, (BIG, "easy"): 0.99, (BIG, "hard"): 0.92}  # invented


@dataclass(frozen=True)
class Strategy:
    answer_by: str = "big"  # "big", "small" or "router"
    small_helpers: bool = False  # classify and choose tool with the small model
    trim: bool = False  # cut the tool result from 7000 to 1500 tokens
    cache: bool = False  # stable text first, so that it can be cached


BASE = Strategy()
STRATEGIES = {
    "start": BASE,
    "+ trim tool results": (trimmed := replace(BASE, trim=True)),
    "+ prompt order for cache": (cached := replace(trimmed, cache=True)),
    "+ small model for helpers": (helpers := replace(cached, small_helpers=True)),
    "+ router for the answer": replace(helpers, answer_by="router"),
    "+ small model everywhere": replace(helpers, answer_by="small"),
}
PARTS = {"classify": (1400, 500, 40), "choose tool": (3500, 1500, 60), "answer": (3500, 1500, 250)}  # fixed, rest, output


def simulated_model(strategy: Strategy):
    def call(model: str, prompt: str, max_out: int) -> tuple[str, Usage]:
        fixed, rest, out = PARTS[prompt.strip()]
        if prompt.strip() == "answer":
            rest += 1500 if strategy.trim else 7000
        return "ok", Usage(fixed + rest, out, fixed if strategy.cache else 0)
    return call


def run(strategy: Strategy, seed: int = 13) -> tuple[float, int, BudgetedLLM]:
    llm = BudgetedLLM(simulated_model(strategy), per_user_day=99, per_day=99)
    rng = random.Random(seed)
    solved = 0
    helper = SMALL if strategy.small_helpers else BIG
    for i in range(TASKS):
        kind = "hard" if rng.random() < 0.2 else "easy"
        looks = kind if rng.random() < 0.9 else ("easy" if kind == "hard" else "hard")  # the router can be wrong
        by = {"big": BIG, "small": SMALL, "router": BIG if looks == "hard" else SMALL}[strategy.answer_by]
        who = {"user": f"u-{i % 50}", "task": f"t-{i}"}
        # The spaces only give the prompt a realistic length, so that the reservation is realistic too.
        llm.ask("classify" + " " * 6000, model=helper, node="classify", **who)
        llm.ask("choose tool" + " " * 15000, model=helper, node="choose tool", **who)
        llm.ask("answer" + " " * 36000, model=by, node="answer", **who)
        solved += rng.random() < RIGHT[by, kind]
    dollars = sum(line[-1] for line in llm.report("node"))
    return dollars, solved, llm


def print_ledger(llm: BudgetedLLM, column: str) -> None:
    print(f"\n{column:22} calls  tokens in  tokens out  dollars")
    for name, calls, tokens_in, tokens_out, dollars in llm.report(column):
        print(f"{name:22} {calls:5}  {tokens_in:9,}  {tokens_out:10,}  ${dollars:.5f}")


def ask_real(question: str) -> int:
    llm = BudgetedLLM(groq_call, per_task=0.001)
    try:
        print(llm.ask(question, model=os.getenv("LLM_MODEL", BIG), user="me", task="t-1", node="answer", max_out=300))
    except BudgetExceeded as e:
        print("refused before the call:", e)
    except NotSent as e:
        print("the model was not reached, nothing to pay:", e)
    except Exception as e:
        print("unclear if the model has worked, the reservation stays:", type(e).__name__)
    print_ledger(llm, "status")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare ways to save tokens")
    parser.add_argument("--repair", type=float, default=0.50, help="dollars for a person to repair one task")
    parser.add_argument("--ask", metavar="QUESTION", help="one real call on Groq")
    args = parser.parse_args()
    if args.ask:
        if not os.getenv("GROQ_API_KEY"):
            parser.error("--ask needs GROQ_API_KEY in .env")
        return ask_real(args.ask)

    print(f"{TASKS} tasks                  | tokens | solved | tokens per solved task | tokens + repair")
    best = None
    for name, strategy in STRATEGIES.items():
        dollars, solved, llm = run(strategy)
        total = dollars + (TASKS - solved) * args.repair
        print(f"{name:26} | ${dollars:5.2f} | {solved / TASKS:6.1%} | ${dollars / solved:21.5f} | ${total:.2f}")
        if best is None or total < best[0]:
            best = (total, name, llm)
    print(f"\nbest in total: {best[1]}")
    print_ledger(best[2], "node")
    print_ledger(best[2], "model")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# BREAK IT: in run(), give BudgetedLLM the limit per_task=0.0066. The very first task is refused, although its real cost
# would be only 0.0065 dollars. The limit looks at the worst case. How big must it be, so that it stops loops but never
# normal work?
