"""
FUNDAMENTALS - Rollback

When something is wrong: first go back, then search for the reason. Going back must be boring:
  * one command, no build, no meeting. The old release is still there, only a pointer changes
  * everybody on duty may do it
  * practise it before you need it

What a rollback does NOT repair:
  * emails that were sent and money that was paid (chapter 14, compensation)
  * DATA in a new form. If r2 writes something that r1 cannot read, you cannot go back any more
  * running conversations. They may contain messages and tool calls of the new release

So change data in two steps. First a release that can READ both forms, and only later a release that WRITES the new one.

A useful number is the time from "it is broken" to "it works again". DORA calls it failed deployment recovery time.

Read first:
  - DORA metrics: https://dora.dev/guides/dora-metrics-four-keys/

Run:  python topics/04_rollback.py
"""
import _common  # noqa: F401


# What the agent remembers about a customer. The new form has a list, because people have more than one allergy.
def write_old(allergy: str) -> dict:
    return {"allergy": allergy}


def write_new(allergy: str) -> dict:
    return {"allergies": [allergy]}


def read_old(memory: dict) -> str:
    return memory["allergy"]


def read_both(memory: dict) -> str:
    return ", ".join(memory["allergies"]) if "allergies" in memory else memory["allergy"]


RELEASES = {
    "r1": (read_old, write_old),
    "r2": (read_both, write_old),  # reads both, still writes the old form
    "r3": (read_both, write_new),
}


def story(steps: list[str]) -> None:
    """In every step, this release is live. It greets all known customers, and one new customer comes."""
    memories = []
    for number, name in enumerate(steps):
        read, write = RELEASES[name]
        memories.append(write(["nuts", "milk", "gluten", "soy"][number]))
        try:
            print(f"   {name}: {[read(m) for m in memories]}")
        except KeyError as e:
            print(f"   {name}: CRASH, field {e} is missing. We cannot go back!")


if __name__ == "__main__":
    print("from r1 directly to r3, and back:")
    story(["r1", "r3", "r1"])
    print("one step after the other, and back:")
    story(["r1", "r2", "r3", "r2"])

# BREAK IT: roll back two steps in the second story: ["r1", "r2", "r3", "r1"]. The first rollback is safe, the second one
# is not. So know how far back you can go.
