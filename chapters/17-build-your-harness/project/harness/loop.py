"""
THE LOOP - ask the model, run the tools, repeat. Everything else is plugged in here.

One round:
  context.build -> hooks.before_model -> MODEL -> hooks.after_model -> save
                -> for each tool call: clean the arguments -> hooks -> permission -> run -> save the result

Three ideas to notice:
  * Every end has a REASON. "done" is only one of them, and the caller must look at it.
  * The model says "done", but verify() decides. If something is wrong, the model gets the problem and goes on.
  * Everything is saved before the next step. So the run can continue after a crash, see repair().
"""
from collections.abc import Callable
from dataclasses import dataclass

from .context import Context
from .hooks import Hook, Stop
from .models import Call, Model
from .permissions import Permissions
from .session import Session
from .tools import Registry, ToolError


@dataclass
class Result:
    reason: str  # done, max_steps, repeated_call, budget, context_full, marker, model_error, not_verified ...
    text: str
    steps: int


class Harness:
    def __init__(self, model: Model, tools: Registry, permissions: Permissions, context: Context, session: Session,
                 approve: Callable[[str, dict, str], bool], hooks: list[Hook] | None = None,
                 verify: Callable[[], str | None] = lambda: None, max_steps: int = 15, max_repeats: int = 3,
                 careful_repair: bool = True) -> None:
        self.model, self.tools, self.permissions, self.context = model, tools, permissions, context
        self.session, self.approve, self.hooks, self.verify = session, approve, hooks or [], verify
        self.max_steps, self.max_repeats, self.careful_repair = max_steps, max_repeats, careful_repair

    def run(self, task: str | None = None) -> Result:
        """With a task: a new request. Without: continue where the saved session stopped."""
        step = 0
        try:
            self.repair()
            if task:
                self.session.add({"role": "user", "content": task})
            if not self.session.messages:
                raise Stop("no_task", "this session is empty")
            last = self.session.messages[-1]
            if last["role"] == "assistant":  # there is an answer already, but was it ever checked?
                problem = self.verify()
                if not problem:
                    return self.end(Result("done", last["content"], 0))
                self.add_problem(problem)
            corrections, recent = 0, []
            for step in range(1, self.max_steps + 1):
                reply = self.ask_model()
                if not reply.calls:
                    problem = self.verify()
                    if not problem:
                        return self.end(Result("done", reply.text, step))
                    corrections += 1
                    if corrections > 2:
                        raise Stop("not_verified", problem)
                    self.add_problem(problem)
                for call in reply.calls:
                    text = self.run_tool(call)
                    self.session.add_result(call.id, text)
                    recent.append((call.name, call.args, text))
                same = recent[-self.max_repeats:]
                if len(same) == self.max_repeats and all(r == same[0] for r in same):
                    raise Stop("repeated_call", f"{same[0][0]} gave the same result {self.max_repeats} times")
            raise Stop("max_steps", f"not finished after {self.max_steps} steps")
        except Stop as stop:
            return self.end(Result(stop.reason, stop.detail, step))

    def add_problem(self, problem: str) -> None:
        self.session.add({"role": "user", "content": f"[automatic check] Not finished: {problem}"})

    def ask_model(self):
        view = self.context.build(self.session.messages)
        for hook in self.hooks:
            hook.before_model(view)
        try:
            reply = self.model(view, self.tools.schemas())
        except Exception as e:  # network, rate limit, context too long. The session is saved: continue later
            raise Stop("model_error", f"{type(e).__name__}: {str(e)[:200]}") from e
        self.session.add_usage(reply.tokens_in + reply.tokens_out)  # first the cost: it is spent in every case
        if not reply.calls and (reply.cut or not reply.text):
            raise Stop("bad_answer", "the answer is empty, or was cut at the token limit")
        for hook in self.hooks:
            hook.after_model(reply)
        self.session.add(reply.message())
        return reply

    def run_tool(self, call: Call) -> str:
        """The only way from the model to the world. The answer is always text for the model."""
        try:
            args = self.tools.clean(call.name, call.args)  # from here on, only the CLEAN arguments are used
        except ToolError as e:
            return self.after_tool(call.name, call.args or {}, "invalid", f"ERROR {e}")
        try:
            for hook in self.hooks:
                hook.before_tool(call.name, args)
        except Stop as stop:  # save it as the result, so that the model does not try again in a continued session
            self.session.add_result(call.id, f"ERROR stopped by a guardrail: {stop.reason}. Do not try again.")
            raise
        kind = self.tools.kind(call.name)
        decision, why = self.permissions.decide(call.name, kind, args, self.session.tainted)
        if decision == "ask":
            decision = "approved" if self.approve(call.name, dict(args), why) else "declined"
        if decision == "deny":
            return self.after_tool(call.name, args, decision, f"ERROR not allowed: {why}. Do not try another way.")
        if decision == "declined":
            return self.after_tool(call.name, args, decision, "ERROR a person said no. Do not try again.")
        if self.permissions.from_strangers(args):
            self.session.add_tainted()  # before the text is read, so a crash cannot lose this fact
        self.session.add_started(call.id)
        return self.after_tool(call.name, args, decision, self.tools.run(call.name, args))

    def after_tool(self, name: str, args: dict, decision: str, text: str) -> str:
        for hook in self.hooks:
            hook.after_tool(name, args, decision, text)
        return text

    def repair(self) -> None:
        """After a crash, some tool calls have no result. The API needs one for each call, and we must not lie."""
        for call in self.session.open_calls():
            if not self.careful_repair:
                text = self.run_tool(call)  # the naive way: "just do it again"
            elif call.id not in self.session.started:
                text = "NOT DONE. The program was stopped before this call. Call it again if you still need it."
            elif self.tools.kind(call.name) == "read":
                text = "The program was stopped during this call. Call it again if you still need it."
            else:
                text = ("UNKNOWN. The program was stopped during this action, so it may be done already. "
                        "Look at the files (sent emails: outbox.jsonl) before you do it again.")
            self.session.add_result(call.id, text)

    def end(self, result: Result) -> Result:
        for hook in self.hooks:
            hook.on_end(result.reason, result.steps)
        return result
