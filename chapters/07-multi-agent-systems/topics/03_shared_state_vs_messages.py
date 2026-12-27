"""
FUNDAMENTALS - What does the other agent know?

Agents cannot read each other's minds. There are two ways to share information:

  SHARED STATE - all agents read and write one state. Nothing gets lost, but every agent also sees everything:
                 more tokens, more distraction, and secrets reach agents that do not need them.
  MESSAGES     - each agent gets only what the sender wrote for it. Clean and cheap, but the sender may forget
                 something important.

The dangerous case is parallel work. Every action contains small DECISIONS nobody talks about: units, names, style,
which library. Two agents that cannot see each other will decide differently, and the parts do not fit together.
Two ways out:
  1. Decide the shared things FIRST and send them to everybody.
  2. Let many agents read and think, but let only ONE of them write the result.

Read first:
  - Cognition, don't build multi-agents (implicit decisions): https://cognition.com/blog/dont-build-multi-agents
  - Cognition, what is working now (one writer): https://cognition.com/blog/multi-agents-working

Run:  python topics/03_shared_state_vs_messages.py
"""
import _common  # noqa: F401


def backend_agent(task: dict) -> dict:
    """Builds an API field. If nobody told it the name and the unit, it chooses its own."""
    d = task.get("decisions", {})
    return {"sends": f"{d.get('field', 'delivery_time')} in {d.get('unit', 'minutes')}"}


def frontend_agent(task: dict) -> dict:
    """Reads that field. Same freedom, other habits."""
    d = task.get("decisions", {})
    return {"reads": f"{d.get('field', 'deliveryTime')} in {d.get('unit', 'hours')}"}


def build(task: dict) -> None:
    back, front = backend_agent(task), frontend_agent(task)
    fits = back["sends"] == front["reads"]
    print(f"   backend sends '{back['sends']}', frontend reads '{front['reads']}' -> fits together: {fits}")


# SHARED STATE: what one worker needs, and what it would see if we passed the whole state
state = {
    "goal": "show the delivery time",
    "decisions": {"field": "eta", "unit": "minutes"},
    "customer_card": "4242 4242 4242 4242",
    "old_chat": "blah " * 200,
}


def message_for_worker(s: dict) -> dict:
    """Write the message on purpose: the goal, the decisions, and nothing else."""
    return {"goal": s["goal"], "decisions": s["decisions"]}


if __name__ == "__main__":
    print("message with the goal only (each agent did a good job!):")
    build({"goal": state["goal"]})
    print("message with goal + shared decisions:")
    build(message_for_worker(state))

    print("\nwhole state :", len(str(state)), "characters, card visible:", "customer_card" in state)
    print("own message :", len(str(message_for_worker(state))), "characters, card visible: False")

# BREAK IT: delete "unit" from the decisions. The field name matches, and the app now shows 90 hours instead of 90
# minutes. A forgotten decision does not crash anything, it is simply wrong.
