"""
FUNDAMENTALS - Kill switch and incident response

A KILL SWITCH stops an agent now, without a new release. Ask yourself: at 3 in the morning, can the person on duty stop
one agent in one minute, without the developer?

What a good one looks like:
  * It is checked before EVERY action, not only at the start of a run. A run can take an hour.
  * It is outside of the agent, where the tools are. An agent that has gone wrong will not stop itself.
  * It has levels: one agent, one tool, everything.
  * If the switch cannot be read, the answer is STOP (FAIL CLOSED).
  * Stopping is easy, starting again needs a reason.
  * It is tested regularly. An untested switch is a hope.

"Safe state": think about half-finished work. Money is paid, but the email is not sent. Chapter 14 shows how to repair it.

After the stop comes the INCIDENT work: 1. stop  2. revoke the tokens  3. find out what was done, from the audit log
4. undo it and inform people  5. repair, and add a test (chapter 8)  6. only then start again.

Read first:
  - EU AI Act, article 14, with the stop button: https://artificialintelligenceact.eu/article/14/

Run:  python topics/08_kill_switch_and_incident.py
"""
import _common  # noqa: F401


class Switch:
    def __init__(self) -> None:
        self.stopped: set[str] = set()  # "agent:refund-agent", "tool:refund" or "all"
        self.reachable = True

    def allows(self, agent: str, tool: str) -> bool:
        if not self.reachable:
            return False  # fail closed
        return not self.stopped & {"all", f"agent:{agent}", f"tool:{tool}"}


def run(agent: str, orders: list[str], switch: Switch, log: list[tuple], stop_after: int | None = None) -> None:
    for i, order in enumerate(orders):
        if i == stop_after:
            switch.stopped.add(f"agent:{agent}")  # a person pushes the button while the run is active
        ok = switch.allows(agent, "refund")
        log.append((agent, "refund", order, "done" if ok else "stopped"))
        if not ok:
            return


if __name__ == "__main__":
    switch, log = Switch(), []
    run("refund-agent", ["A-1", "A-2", "A-3", "A-4", "A-5"], switch, log, stop_after=2)
    run("other-agent", ["B-1"], switch, log)
    for line in log:
        print("  ", *line)
    print("to check and undo:", [order for agent, _, order, result in log if (agent, result) == ("refund-agent", "done")])

    switch.reachable = False
    print("switch not reachable, other-agent may work:", switch.allows("other-agent", "refund"))

# BREAK IT: move the check in front of the loop: call switch.allows once, and use the result for all orders. The button is
# pushed after two refunds, and all five are paid.
