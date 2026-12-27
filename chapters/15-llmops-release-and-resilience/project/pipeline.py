"""
CHAPTER 15 PROJECT, part 2 - The way of a release: gate -> canary -> everybody, and back

  gate r2        the golden cases, compared with the live release. The result is saved with the fingerprint
  canary r2      gives it to 10% of the users. Refused if exactly this content has not passed the gate
  traffic        one simulated day of users
  check          compares canary and control: wait, STOP (goes back by itself), or ready
  promote        everybody gets it. Refused if `check` has not said "ready"
  rollback       back to the release before, at once
  status         what is live, and what has happened

Run:
  python project/pipeline.py demo               the story of five releases (no key needed, 5 seconds)
  python project/pipeline.py gate r2
  python project/pipeline.py gate r2 --live     the same with the real model on Groq (24 calls)

Exit codes: 0 = OK, 1 = blocked, 2 = could not measure, or not enough data yet. So a CI pipeline can use it, see
ci-example.yml.
"""
import argparse
import hashlib
import json
import os
import random
import sys
from datetime import datetime, timezone
from math import sqrt
from pathlib import Path

from dotenv import load_dotenv

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
load_dotenv(Path(__file__).resolve().parents[3] / ".env")

from ticket_agent import Answer, Release, has_key, load, sort_ticket  # noqa: E402  (after load_dotenv)

HERE = Path(__file__).parent
STATE = HERE / "state.json"
START = {"live": "r1", "before": None, "canary": None, "ready": False, "passed": {}, "counts": {}, "history": []}
CANARY_PERCENT, LEAST = 10, 200


def read_state() -> dict:
    return json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else json.loads(json.dumps(START))


def save_state(state: dict, what: str | None = None) -> None:
    if what:
        state["history"].append(f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M} {what}")
        print("  ", what)
    new = STATE.with_suffix(".new")
    new.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(new, STATE)


# ---------------------------------------------------------------- GATE
def run_cases(release: Release, cases: list[dict], live: bool) -> dict[str, bool]:
    """A wrong format counts as failed. An API error is NOT caught: then we know nothing about the release."""
    results = {}
    for case in cases:
        try:
            results[case["id"]] = sort_ticket(release, case["text"], live) == Answer(case["team"], case["urgent"])
        except ValueError:  # also broken JSON
            results[case["id"]] = False
    return results


def gate(name: str, live: bool) -> int:
    state, new = read_state(), load(name)
    old = load(state["live"])
    cases = [json.loads(x) for x in (HERE / "golden.jsonl").read_text(encoding="utf-8").splitlines()]
    print(f"gate {name} ({new.fingerprint}) against {old.name}, {new.model if live else 'scripted model'}")
    if not live and new.model != old.model:
        print(f"   COULD NOT MEASURE: {new.model} is another model, and the scripted model cannot judge that. Use --live")
        return 2
    try:
        after, before = run_cases(new, cases, live), run_cases(old, cases, live)
    except Exception as e:  # rate limit, network
        print(f"   COULD NOT MEASURE: {type(e).__name__}. This is not a pass.")
        return 2
    print(f"   {old.name}: {sum(before.values())}/{len(cases)}, {name}: {sum(after.values())}/{len(cases)}, "
          f"fixed: {[c for c in after if after[c] and not before[c]]}")
    critical = {c["id"] for c in cases if c["critical"]}
    reasons = [f"critical case fails: {c}" for c, ok in after.items() if not ok and c in critical]
    reasons += [f"worked before: {c}" for c, ok in after.items() if not ok and before[c] and c not in critical]
    if reasons:
        state["passed"].pop(new.fingerprint, None)
        save_state(state, f"{name} BLOCKED by the gate: {'; '.join(reasons)}")
        return 1
    state["passed"][new.fingerprint] = "live model" if live else "scripted model"
    save_state(state, f"{name} passed the gate")
    return 0


# ---------------------------------------------------------------- CANARY
def in_canary(user: str, release: str) -> bool:
    return int(hashlib.sha256(f"{release}:{user}".encode()).hexdigest(), 16) % 100 < CANARY_PERCENT


def canary(name: str) -> int:
    state, new = read_state(), load(name)
    if name == state["live"]:
        print(f"   {name} is already live")
        return 1
    if new.fingerprint not in state["passed"]:
        print(f"   REFUSED: this content of {name} ({new.fingerprint}) has not passed the gate")
        return 1
    if state["canary"]:
        print(f"   REFUSED: {state['canary']} is still running. One canary at a time")
        return 1
    state |= {"canary": name, "canary_print": new.fingerprint, "ready": False, "counts": {}}
    save_state(state, f"{name} goes to {CANARY_PERCENT}% of the users")
    return 0


TICKETS = [  # what users write in real life. (text, right team, urgent). About 1 of 6 writes German
    ("Where is my refund?", "money", False), ("My box is late", "delivery", False), ("I cannot log in", "account", False),
    ("Do you have vegan snacks?", "other", False), ("The box arrived crushed", "delivery", False),
    ("Meine Rechnung fehlt", "money", False), ("Mein Paket ist kaputt", "delivery", False),
    ("Please send the invoice again", "money", False), ("Great cookies!", "other", False),
    ("I feel sick after your nuts", "other", True), ("My address is wrong", "account", False),
    ("Refund for A-100 please", "money", False),
]


def traffic(requests: int, seed: int) -> int:
    """Each user gets one release. The signal is: did a person have to move the ticket to another team?"""
    state, rng = read_state(), random.Random(seed)
    releases = {r: load(r) for r in (state["live"], state["canary"]) if r}
    if state["canary"] and releases[state["canary"]].fingerprint != state["canary_print"]:
        print(f"   STOPPED: somebody has changed the file of {state['canary']} during the canary")
        return 1
    for _ in range(requests):
        user = f"user-{rng.randrange(5000)}"
        name = state["canary"] if state["canary"] and in_canary(user, state["canary"]) else state["live"]
        text, team, urgent = rng.choice(TICKETS)
        wrong = sort_ticket(releases[name], text) != Answer(team, urgent) or rng.random() < 0.02  # 2% other reasons
        bad, total = state["counts"].get(name, [0, 0])
        state["counts"][name] = [bad + wrong, total + 1]
    save_state(state)
    print(f"   {requests} tickets.", ", ".join(f"{n}: {b} of {t} corrected by people ({b / t:.1%})"
                                               for n, (b, t) in sorted(state["counts"].items())))
    return 0


def check() -> int:
    state = read_state()
    name, live = state["canary"], state["live"]
    if not name:
        print("   no canary is running")
        return 1
    (bad_new, all_new), (bad_old, all_old) = (state["counts"].get(n, [0, 0]) for n in (name, live))
    if min(all_new, all_old) < LEAST:
        print(f"   WAIT: {all_new} canary tickets, at least {LEAST} are needed")
        return 2
    both = (bad_new + bad_old) / (all_new + all_old)
    luck = sqrt(both * (1 - both) * (1 / all_new + 1 / all_old))
    if bad_new / all_new - bad_old / all_old > 2 * luck:
        state |= {"canary": None, "ready": False}
        state["passed"].pop(state["canary_print"], None)  # the gate was wrong about this one, so its pass is gone
        save_state(state, f"{name} STOPPED in the canary, all users are back on {live}")
        return 1
    state["ready"] = True
    save_state(state, f"{name} is ready, no problem seen")
    return 0


def promote() -> int:
    state = read_state()
    if not state["canary"] or not state["ready"] or load(state["canary"]).fingerprint != state["canary_print"]:
        print("   REFUSED: no canary that is checked, ready and unchanged")
        return 1
    state |= {"before": state["live"], "live": state["canary"], "canary": None, "ready": False, "counts": {}}
    save_state(state, f"{state['live']} is live for everybody")
    return 0


def rollback(reason: str) -> int:
    """No tests and no questions here. Going back must always be possible."""
    state = read_state()
    if state["canary"]:
        name = state["canary"]
        state |= {"canary": None, "ready": False}
        save_state(state, f"canary {name} ended by hand: {reason}")
        return 0
    if not state["before"]:
        print("   there is no release to go back to")
        return 1
    bad = state["live"]
    state |= {"live": state["before"], "before": None, "counts": {}}
    save_state(state, f"ROLLBACK from {bad} to {state['live']}: {reason}")
    return 0


def status() -> int:
    state = read_state()
    print(f"live: {state['live']} ({load(state['live']).fingerprint})")
    print(f"canary: {state['canary']}, before: {state['before']}")
    print(*state["history"], sep="\n")
    return 0


def demo() -> int:
    global STATE
    STATE = HERE / "demo-state.json"  # does not touch your own state
    STATE.unlink(missing_ok=True)
    try:
        print("--- r2: allergies are always urgent")
        story = [gate("r2", False), canary("r2"), traffic(500, 1), check(), traffic(3000, 2), check(), promote()]
        print("\n--- r3: a shorter prompt, to save tokens")
        story += [gate("r3", False), canary("r3")]
        print("\n--- r5: the smaller model")
        story += [gate("r5", False), canary("r5")]
        print("\n--- r4: no spam in other languages. All golden cases are green ...")
        story += [gate("r4", False), canary("r4"), traffic(3000, 3), check()]
        print("\n--- and if something is wrong with r2 too?")
        story += [rollback("too many urgent tickets"), rollback("again")]
        print("\nThe golden cases have no German ticket. The next step is a new case in golden.jsonl (topic 08).")
        return 0 if story == [0, 0, 0, 2, 0, 0, 0, 1, 1, 2, 1, 0, 0, 0, 1, 0, 1] else 1
    finally:
        STATE.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Release pipeline for the ticket agent")
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("gate")
    p.add_argument("release")
    p.add_argument("--live", action="store_true", help="use the real model on Groq")
    commands.add_parser("canary").add_argument("release")
    p = commands.add_parser("traffic")
    p.add_argument("--requests", type=int, default=3000)
    p.add_argument("--seed", type=int, default=1)
    commands.add_parser("rollback").add_argument("--reason", required=True)
    for name in ("check", "promote", "status", "demo"):
        commands.add_parser(name)
    args = parser.parse_args()
    if args.command == "gate":
        if args.live and not has_key():
            parser.error("--live needs GROQ_API_KEY in .env")
        return gate(args.release, args.live)
    if args.command == "canary":
        return canary(args.release)
    if args.command == "traffic":
        return traffic(args.requests, args.seed)
    if args.command == "rollback":
        return rollback(args.reason)
    return {"check": check, "promote": promote, "status": status, "demo": demo}[args.command]()


if __name__ == "__main__":
    sys.exit(main())

# BREAK IT: add a German case to golden.jsonl, for example
#   {"id": "german", "text": "Meine Rechnung fehlt", "team": "money", "urgent": false, "critical": false}
# and start the demo again. Now r4 is already blocked by the gate, and no user ever sees it. (The demo ends with exit
# code 1 then, because it expects the old story.)
