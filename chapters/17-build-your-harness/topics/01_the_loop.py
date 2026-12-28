"""
FUNDAMENTALS - The loop, and why it ends

Agent = model + harness. The model writes text and tool calls. Everything else is the harness: your code.
Its heart is the loop of chapter 6: ask the model, run the tools, ask again. That is 10 lines. The interesting question
is another one: WHEN DOES IT END?
  done           the model answered without a tool call
  max_steps      too many rounds
  repeated_call  the same call gave the same result several times. The model is stuck, more rounds only cost money
  model_error    the provider is down, or the context is too long
Always give back the reason together with the text. If you give back only a text, "I stopped" looks like an answer.

The model is a plain function here: messages in, reply out. So we can test the loop with a script instead of an LLM.

Read first:
  - OpenAI, unrolling the Codex agent loop: https://openai.com/index/unrolling-the-codex-agent-loop/

Run:  python topics/01_the_loop.py
"""
import _common  # noqa: F401

STOCK = {"mango": "12 bags", "almonds": "sold out"}


def get_stock(product: str) -> str:
    return STOCK.get(product, "ERROR unknown product")


def run(model, task: str, max_steps: int = 6, max_repeats: int = 3) -> tuple[str, str]:
    messages, recent = [("user", task)], []
    for step in range(1, max_steps + 1):
        try:
            reply = model(messages)
        except Exception as e:
            return "model_error", type(e).__name__
        if isinstance(reply, str):  # a text and no tool call: the model is finished
            return "done", reply
        name, argument = reply
        result = get_stock(argument)
        messages += [("call", reply), ("tool", result)]
        print(f"  {step}. {name}({argument!r}) -> {result}")
        recent.append((reply, result))
        last = recent[-max_repeats:]
        if len(last) == max_repeats and len(set(last)) == 1:  # same call AND same result
            return "repeated_call", f"{name}({argument!r})"
    return "max_steps", f"not finished after {max_steps} steps"


def good_model(messages):
    return ("get_stock", "mango") if len(messages) == 1 else f"We have {messages[-1][1]} of mango."


def stuck_model(messages):
    return "get_stock", "mangoo"  # a typing mistake, and it never learns


def wandering_model(messages):
    return "get_stock", ["mango", "almonds"][len(messages) // 2 % 2]  # always something else, but never finished


def broken_model(messages):
    raise TimeoutError


if __name__ == "__main__":
    for model in (good_model, stuck_model, wandering_model, broken_model):
        print(model.__name__)
        reason, text = run(model, "How much mango do we have?")
        print(f"  => {reason}: {text}")

# BREAK IT: call run(..., max_repeats=99). The stuck model now runs until max_steps: the double number of calls, the
# same (missing) answer. With max_steps=50 it would be 50 calls.
