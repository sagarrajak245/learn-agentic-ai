"""
FUNDAMENTALS - Hooks: add things without touching the loop

Tracing, budget, guardrails, a message to Slack: if all of this is written into the loop, nobody can read the loop any
more. So the loop has fixed places where it calls other code: before_model, before_tool, after_tool ... Such a piece of
code is a HOOK. It can look (tracing) or stop the run (guardrail). LangChain calls the same idea middleware.

What if the hook itself has a bug?
  a guardrail must FAIL CLOSED: no check, no action
  tracing may FAIL OPEN: a full disk for the logs should not stop the shop. But somebody must notice it
And the order counts: the first hook that stops wins, and the hooks after it see nothing. So the trace comes first.

Read first:
  - Claude Code, hooks: https://code.claude.com/docs/en/hooks

Run:  python topics/07_hooks.py
"""
import _common  # noqa: F401


class Stop(Exception):
    pass


class Trace:
    must_work = False

    def __init__(self, disk_full: bool = False) -> None:
        self.lines, self.disk_full = [], disk_full

    def before_tool(self, name: str, args: dict) -> None:
        if self.disk_full:
            raise OSError("no space left")
        self.lines.append(name)


class MaxRefund:
    must_work = True

    def before_tool(self, name: str, args: dict) -> None:
        if name == "refund" and args["euros"] > 100:  # KeyError, if the argument has another name
            raise Stop("more than 100 euros")


def run_tool(hooks: list, name: str, args: dict) -> str:
    """The loop only knows: call all hooks, then run the tool."""
    for hook in hooks:
        try:
            hook.before_tool(name, args)
        except Stop as e:
            return f"STOPPED by {type(hook).__name__}: {e}"
        except Exception as e:  # a bug in the hook
            if hook.must_work:
                return f"STOPPED, {type(hook).__name__} is broken: {type(e).__name__}"
            print(f"   warning: {type(hook).__name__} is broken: {e}")
    return "tool was executed"


if __name__ == "__main__":
    trace = Trace()
    hooks = [trace, MaxRefund()]
    print("40 euros         :", run_tool(hooks, "refund", {"euros": 40}))
    print("4000 euros       :", run_tool(hooks, "refund", {"euros": 4000}))
    print("other argument   :", run_tool(hooks, "refund", {"amount": 4000}))
    print("trace has a bug  :", run_tool([Trace(disk_full=True), MaxRefund()], "refund", {"euros": 40}))
    print("in the trace     :", trace.lines)

# BREAK IT: set must_work = False in MaxRefund. Somebody renames the argument to "amount", the check breaks, there is
# only a warning, and 4000 euros are paid.
