"""
CHAPTER 12 PROJECT, part 3 - The control centre

Run:
  python project/control.py run refund-agent --user priya          an agent works through the orders of Priya
  python project/control.py run refund-agent --user priya --slow   2 seconds per step, so that you can stop it
  python project/control.py stop refund-agent --by mia --reason "pays too much"     in a SECOND terminal
  python project/control.py report refund-agent                    what has it done? The first question after a stop
  python project/control.py start refund-agent --by sam --reason "limit repaired"
  python project/control.py agents                                 all agents and their state

`stop` also accepts tool:refund (one tool for all agents) and all.

There is no LLM here. The "agent" has a fixed plan, because the topic is the control around it. The gateway would not
notice the difference: it never trusts the plan, whoever made it.
"""
import argparse
import json
import os
import sys
import time

import tokens
import tool_gateway as gateway

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PLAN = [("get_order", "A-100"), ("refund", "A-100"), ("refund", "A-101"), ("refund", "A-102"), ("refund", "A-200")]


def ask_person(action: dict) -> tuple[str, bool]:
    """Shows the real action. If nobody can answer (for example in a pipeline), this fails, and that means no."""
    print(f"   APPROVAL NEEDED: {action['tool']} {action['euros']} euros for {action['order']}, "
          f"{action['agent']} on behalf of {action['user']}")
    person = input("   your name: ").strip().lower() or "nobody"
    return person, input("   type yes to approve: ").strip().lower() == "yes"


def run(agent: str, user: str, slow: bool) -> int:
    try:
        entry = gateway.check_agent(agent)
        token = tokens.exchange(tokens.login(user), agent, entry["tools"])
    except (gateway.Refused, PermissionError) as e:
        gateway.audit(agent=agent, user=user, result="refused", reason=str(e))
        print("no token:", e)
        return 1
    for tool, order in PLAN:
        if slow:
            time.sleep(2)
        try:
            print(f"   {tool} {order}: {gateway.call(token, tool, order, ask_person)}")
        except gateway.Refused as e:
            print(f"   {tool} {order}: REFUSED, {e}")
            if "kill switch" in str(e):
                print("   run ended")
                return 1
    return 0


def save_switch(state: dict[str, str]) -> None:
    """First a new file, then rename. A reader never sees a half-written file."""
    new = gateway.SWITCH.with_suffix(".new")
    new.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(new, gateway.SWITCH)


def switch_name(target: str) -> str:
    if target == "all":
        return target
    kind, _, name = target.rpartition(":")
    kind = kind or "agent"
    known = {"agent": gateway.read_registry(), "tool": tokens.RIGHT_FOR}
    if name not in known.get(kind, {}):
        raise SystemExit(f"unknown {kind} '{name}'. Nothing was changed!")  # a typing error must be loud
    return f"{kind}:{name}"


def change(target: str, by: str, reason: str, stop: bool) -> int:
    name = switch_name(target)
    try:
        state = gateway.read_switch()
    except ValueError:
        if not stop:
            raise SystemExit("switch.json is damaged. Everything is stopped. Repair the file first.") from None
        state = {"all": "switch.json was damaged"}
    if stop:
        state[name] = f"{by}: {reason}"
    elif state.pop(name, None) is None:
        print(f"{name} is not stopped")
        return 1
    save_switch(state)
    gateway.audit(person=by, target=name, result="stopped" if stop else "started again", reason=reason)
    print(f"{name} {'STOPPED' if stop else 'started again'}")
    return 0


def report(agent: str) -> int:
    lines = []
    if gateway.AUDIT.exists():
        lines = [json.loads(x) for x in gateway.AUDIT.read_text(encoding="utf-8").splitlines()]
    mine = [x for x in lines if x.get("agent") == agent or x.get("target") in (f"agent:{agent}", "all")]
    if not mine:
        print("nothing in the audit log")
        return 1
    for x in mine:
        who = f"person {x['person']}" if "person" in x else f"for {x['user']}"
        what = " ".join(str(x[k]) for k in ("tool", "order") if k in x)
        extra = "; ".join(f"{k}: {x[k]}" for k in ("euros", "approved_by", "reason") if x.get(k))
        print(f"{x['at'][11:19]}  {who:13} {what:15} {x['result']:14} {extra}")
    paid = [x for x in mine if x.get("tool") == "refund" and x["result"] == "done"]
    print(f"\npaid: {sum(x['euros'] for x in paid)} euros in {len(paid)} refunds {[x['order'] for x in paid]}")
    return 0


def agents() -> int:
    for name, entry in gateway.read_registry().items():
        try:
            gateway.check_agent(name)
            state = "may run"
        except gateway.Refused as e:
            state = f"STOPPED, {e}"
        print(f"{name:13} owner {entry['owner']:4} tools {', '.join(entry['tools']):18} {state}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Control centre for agents")
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("run")
    p.add_argument("agent")
    p.add_argument("--user", required=True)
    p.add_argument("--slow", action="store_true")
    for name in ("stop", "start"):
        p = commands.add_parser(name)
        p.add_argument("target")
        p.add_argument("--by", required=True)
        p.add_argument("--reason", required=True)
    commands.add_parser("report").add_argument("agent")
    commands.add_parser("agents")
    args = parser.parse_args()
    if args.command == "run":
        return run(args.agent, args.user, args.slow)
    if args.command in ("stop", "start"):
        return change(args.target, args.by, args.reason, stop=args.command == "stop")
    return report(args.agent) if args.command == "report" else agents()


if __name__ == "__main__":
    sys.exit(main())

# BREAK IT: in tool_gateway.py, delete the line `entry = check_agent(...)` in call() and read the entry with
# read_registry()[who["agent"]] instead. Start a run with --slow and stop the agent from a second terminal. The control
# centre says STOPPED, and the agent goes on until its plan is finished.
