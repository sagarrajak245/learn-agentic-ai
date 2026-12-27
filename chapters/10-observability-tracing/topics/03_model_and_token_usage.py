"""
FUNDAMENTALS - Model and token usage in a trace

A step that calls an LLM is a special span, often called a GENERATION. Record in it:
  * the model you ASKED for and the model that ANSWERED. They can differ: aliases, fallbacks, routing
  * the settings: temperature, maximum tokens
  * the version of the prompt
  * the tokens: input, cached, output, reasoning
  * why it stopped: "stop" is normal, "length" means that the answer was CUT OFF

Many wrong answers are simply cut off answers. The text looks fine, only the last part is missing.

Careful when you add up: count tokens only on the generations. If a parent step also carries the sum of its children, a
simple total counts everything twice.

Read first:
  - LangChain, messages and token usage: https://docs.langchain.com/oss/python/langchain/messages

Run:  python topics/03_model_and_token_usage.py
"""
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.language_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

import _common  # noqa: F401


def reply(text: str, tokens_in: int, tokens_out: int, model: str, reason: str) -> AIMessage:
    """What a real provider sends back, made by hand."""
    usage = {"input_tokens": tokens_in, "output_tokens": tokens_out, "total_tokens": tokens_in + tokens_out}
    return AIMessage(text, usage_metadata=usage, response_metadata={"model_name": model, "finish_reason": reason})


class RecordGenerations(BaseCallbackHandler):
    def __init__(self) -> None:
        self.spans: list[dict] = []

    def on_llm_end(self, response, **kwargs) -> None:
        message = response.generations[0][0].message
        meta, usage = message.response_metadata, message.usage_metadata or {}
        self.spans.append({"kind": "generation", "answered": meta.get("model_name"), "stopped": meta.get("finish_reason"),
                           "tokens": usage.get("total_tokens", 0)})


if __name__ == "__main__":
    asked = "big-model"
    recorder = RecordGenerations()
    model = GenericFakeChatModel(messages=iter([
        reply("get_order", 900, 30, "big-model", "stop"),
        reply("Your box arrives Friday.", 1100, 40, "small-model", "stop"),
        reply("You can return it within 30 days, but only if", 1200, 50, "big-model", "length"),
    ]))
    for question in ("Where is it?", "And when?", "Can I return it?"):
        model.invoke(question, {"callbacks": [recorder]})

    for s in recorder.spans:
        notes = ["another model answered"] if s["answered"] != asked else []
        if s["stopped"] == "length":
            notes.append("answer was cut off")
        print(f"{s['answered']:12} {s['tokens']:5} tokens  stopped: {s['stopped']:7} {', '.join(notes)}")

    total = sum(s["tokens"] for s in recorder.spans)
    everything = [*recorder.spans, {"kind": "agent", "tokens": total}]  # the parent span carries the sum
    print("\nsum of all spans        :", sum(s["tokens"] for s in everything))
    print("sum of generations only :", sum(s["tokens"] for s in everything if s["kind"] == "generation"))

# BREAK IT: remove usage_metadata=usage in reply(). All tokens are 0 now, and there is no error. Some providers send no
# usage while streaming unless you ask for it. A cost of 0 in a dashboard should always make you suspicious.
