"""
MODELS - the harness knows one simple form: model(messages, tools) -> Reply. Behind it can be Groq, another company, or
a script. So the harness can be tested without a key, and the model can be changed in one place.
"""
import json
import os
from collections.abc import Callable
from dataclasses import dataclass, field

from .hooks import MAX_OUT


@dataclass(frozen=True)
class Call:
    id: str
    name: str
    args: dict | None  # None: the model wrote broken JSON


@dataclass
class Reply:
    text: str
    calls: list[Call] = field(default_factory=list)
    tokens_in: int = 0
    tokens_out: int = 0
    cut: bool = False  # the answer reached MAX_OUT

    def message(self) -> dict:
        message: dict = {"role": "assistant", "content": self.text}
        if self.calls:
            message["tool_calls"] = [{"id": c.id, "type": "function", "function": {
                "name": c.name, "arguments": json.dumps(c.args or {}, ensure_ascii=False)}} for c in self.calls]
        return message


Model = Callable[[list[dict], list[dict]], Reply]


def groq(messages: list[dict], tools: list[dict]) -> Reply:
    from groq import BadRequestError, Groq

    client = Groq(max_retries=4, timeout=60)  # waits as long as the server says after a 429
    for attempt in range(3):
        try:
            answer = client.chat.completions.create(
                model=os.getenv("LLM_MODEL", "openai/gpt-oss-120b"), messages=messages, tools=tools, temperature=0,
                max_completion_tokens=MAX_OUT, reasoning_effort="low")
            break
        except BadRequestError as e:  # sometimes the model writes a call that Groq cannot read. Ask once more
            if "tool_use_failed" not in str(e) or attempt == 2:
                raise
    choice = answer.choices[0]
    calls = [Call(c.id, c.function.name, parse(c.function.arguments)) for c in choice.message.tool_calls or []]
    return Reply(choice.message.content or "", calls, answer.usage.prompt_tokens, answer.usage.completion_tokens,
                 choice.finish_reason == "length")


def parse(text: str) -> dict | None:
    try:
        args = json.loads(text or "{}")
    except json.JSONDecodeError:
        return None
    return args if isinstance(args, dict) else None


class Script:
    """Stands in for a model. It plays a fixed list: ("tool", {arguments}) or a final text.

    An entry can also be a function that gets the messages and returns such an entry.
    It refuses a context that is too long, like a real model.
    """
    WINDOW = 6000  # tokens
    count = 0  # for unique call ids, also after a restart

    def __init__(self, *steps) -> None:
        self.steps = list(steps)

    def __call__(self, messages: list[dict], tools: list[dict]) -> Reply:
        from .context import estimate
        size = estimate(messages)
        if size > self.WINDOW:
            raise ValueError(f"context too long: {size} of {self.WINDOW} tokens")
        step = self.steps.pop(0) if len(self.steps) > 1 else self.steps[0]  # the last entry is repeated
        if callable(step):
            step = step(messages)
        if isinstance(step, str):
            return Reply(step, [], size, len(step) // 3)
        Script.count += 1
        return Reply("", [Call(f"call_{os.getpid()}_{Script.count}", *step)], size, 50)
