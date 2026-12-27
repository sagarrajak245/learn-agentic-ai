"""
CHAPTER 9 PROJECT, part 2 - From recorded runs to numbers, and from numbers to alerts

Reads runs.jsonl, shows the numbers of every version side by side, and checks the newest version against the limits.

Design choices to notice:
  * An alert needs enough runs. With 5 runs, one failure is already 20%.
  * Every alert says what to do. An alert without an action is only noise, and people learn to ignore it.
  * Two levels: PAGE wakes somebody up, because users are hurt NOW. TICKET can wait until tomorrow.
  * An unknown model has an unknown price. The cost is then "unknown", and never 0.

Run:
  python project/dashboard.py            exit code 0 = no alert, 1 = alert, 2 = no data
  python project/dashboard.py --version v1
"""
import argparse
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

RUNS = Path(__file__).parent / "runs.jsonl"
MIN_RUNS = 50
GROQ_120B = (0.33, 0.17, 0.71)
PRICES = {  # dollars per 1 million tokens: (input, cached input, output). Groq, December 2026. Check them again!
    "openai/gpt-oss-120b": GROQ_120B,
    "openai/gpt-oss-20b": (0.17, 0.09, 0.36),
    "scripted": GROQ_120B,  # so that the simulation shows realistic money
}
# number -> (limit, is it bad to be "above" or "below", level, what to do)
RULES = {
    "good end": (0.97, "below", "PAGE", "go back to the last version, then read the failed runs"),
    "P95 seconds": (6.0, "above", "PAGE", "compare the time of the LLM and of the tools, look for the slow step"),
    "tool failures": (0.10, "above", "TICKET", "look at the kind of failure, talk to the owner of the tool"),
    "retry rate": (0.10, "above", "TICKET", "a tool gets worse and the retries hide it, check it before it is down"),
    "dollars per resolved": (0.0004, "above", "TICKET", "find the step where the input tokens jump"),
    "escalated": (0.10, "above", "TICKET", "group the escalated runs by reason"),
}


def percentile(values: list[float], p: int) -> float:
    ordered = sorted(values)
    return ordered[max(-(-len(ordered) * p // 100), 1) - 1]


def cost(run: dict) -> float | None:
    if run["model"] not in PRICES:
        return None
    price_in, price_cached, price_out = PRICES[run["model"]]
    return sum((c["in"] - c["cached"]) * price_in + c["cached"] * price_cached + c["out"] * price_out
               for c in run["llm"]) / 1_000_000


def measure(runs: list[dict]) -> dict[str, float | None]:
    n = len(runs)
    ends = [r["outcome"] for r in runs]
    tools = [t for r in runs for t in r["tools"]]
    first = [t for t in tools if t["attempt"] == 1]
    costs = [cost(r) for r in runs]
    resolved = ends.count("resolved")
    # Runs that crashed are not in the latency: a fast crash would make the number look better.
    seconds = [r["ms"] / 1000 for r in runs if r["outcome"] != "error"]
    return {
        "good end": (resolved + ends.count("escalated")) / n,
        "resolved": resolved / n,
        "escalated": ends.count("escalated") / n,
        "P50 seconds": percentile(seconds, 50) if seconds else None,
        "P95 seconds": percentile(seconds, 95) if seconds else None,
        "P99 seconds": percentile(seconds, 99) if seconds else None,
        "tool failures": sum(t["result"] != "ok" for t in tools) / len(tools) if tools else None,
        "retry rate": (len(tools) - len(first)) / len(first) if first else None,
        "tokens in per run": sum(c["in"] for r in runs for c in r["llm"]) / n,
        "tokens out per run": sum(c["out"] for r in runs for c in r["llm"]) / n,
        "dollars per resolved": sum(costs) / resolved if resolved and None not in costs else None,
    }


def text(name: str, value: float | None) -> str:
    if value is None:
        return "unknown"
    if "seconds" in name:
        return f"{value:.1f}"
    if "tokens" in name:
        return f"{value:,.0f}"
    return f"${value:.5f}" if "dollars" in name else f"{value:.1%}"


def alerts(numbers: dict[str, float | None]) -> list[str]:
    found = []
    for name, (limit, bad, level, action) in RULES.items():
        value = numbers[name]
        if value is not None and (value > limit if bad == "above" else value < limit):
            found.append(f"{level:6} {name} is {text(name, value)}, limit {text(name, limit)}\n       -> {action}")
    return sorted(found)  # PAGE comes before TICKET


def main() -> int:
    parser = argparse.ArgumentParser(description="Numbers and alerts from runs.jsonl")
    parser.add_argument("--version", help="check this version instead of the newest one")
    args = parser.parse_args()
    if not RUNS.exists():
        print("no runs yet, start shop_agent.py first")
        return 2
    groups: dict[tuple[str, str], list[dict]] = {}
    for line in RUNS.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        groups.setdefault((r["version"], r["model"]), []).append(r)  # never mix two models in one number
    keys = [k for k in groups if args.version in (None, k[0])]
    if not keys:
        parser.error(f"no runs of version '{args.version}'")
    table = {key: measure(runs) for key, runs in groups.items()}

    print(f"{'':22}" + "".join(f"{version + ' ' + model.split('/')[-1]:>18}" for version, model in table))
    print(f"{'runs':22}" + "".join(f"{len(runs):>18}" for runs in groups.values()))
    for name in next(iter(table.values())):
        print(f"{name:22}" + "".join(f"{text(name, numbers[name]):>18}" for numbers in table.values()))

    key = keys[-1]
    print(f"\nalerts for {key[0]} ({key[1]}):")
    if len(groups[key]) < MIN_RUNS:
        print(f"   not enough data: {len(groups[key])} runs, needed {MIN_RUNS}")
        return 2
    found = alerts(table[key])
    print("\n".join(found) if found else "none")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())

# BREAK IT: remove everything from RULES except "good end". v2 raises no alert now: nearly all customers still get a
# good end, while the agent is slower, more expensive, and close to a real failure.
