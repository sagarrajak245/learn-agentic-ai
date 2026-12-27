"""
FUNDAMENTALS - Failover: the provider is down

Every provider has bad hours. With a FALLBACK, another model or another provider answers. The order is a list:
  big model -> small model of the same provider -> model of another provider -> honest message, or a person

Points that are often forgotten:
  * a fallback is a RELEASE too. It must have passed the evals, with its own prompt if needed. Test it every week
  * some tasks may not fall back. For a refund of 5,000 euros, "please wait" is better than a weaker model
  * DATA: may the text of your customers go to the second provider? Ask before the incident, not in it
  * do not switch for a 400. The request is wrong, and the second model gets the same wrong request
  * one DEADLINE for the whole chain. Three models with 30 seconds each are 90 seconds for the user
  * count it. A fallback that is always active is a quiet incident

Together with chapter 14: a retry is for the same model, the breaker says "do not even try", and the fallback says what
happens then.

Read first:
  - Groq, error codes: https://console.groq.com/docs/errors

Run:  python topics/06_failover.py
"""
from dataclasses import dataclass

import _common  # noqa: F401


class ProviderDown(Exception):
    pass


class BadRequest(Exception):
    pass


@dataclass(frozen=True)
class Model:
    name: str
    seconds: float  # how long it needs, for an answer or for an error
    state: str = "ok"  # "ok", "down"
    may_do: frozenset = frozenset({"chat", "refund"})  # what its evals have proven
    eu: bool = True  # are the data processed where our contract allows it?


def call(model: Model, text: str) -> str:
    if model.state == "down":
        raise ProviderDown
    if not text:
        raise BadRequest
    return "answer"


def ask(chain: list[Model], task: str, text: str, private: bool, deadline: float = 20) -> str:
    used, notes = 0.0, []
    for model in chain:
        if task not in model.may_do:
            notes.append(f"{model.name}: not good enough for {task}")
        elif private and not model.eu:
            notes.append(f"{model.name}: not allowed for private data")
        elif used + model.seconds > deadline:
            notes.append(f"{model.name}: no time left")
        else:
            used += model.seconds
            try:
                return f"{call(model, text)} from {model.name} after {used:g}s {notes or ''}"
            except ProviderDown:
                notes.append(f"{model.name}: down")
            except BadRequest:
                return f"error for the caller, no other model is asked {notes or ''}"
    return f"'We have a problem, a colleague will answer you.' {notes}"


if __name__ == "__main__":
    big, small = Model("big", 8), Model("small", 3, may_do=frozenset({"chat"}))
    other = Model("other-provider", 6, eu=False)
    down = [Model("big", 8, "down"), small, other]
    all_down = [Model("big", 8, "down"), Model("small", 3, "down", small.may_do), other]
    print("normal          :", ask([big, small, other], "chat", "hi", private=True))
    print("big is down     :", ask(down, "chat", "hi", private=True))
    print("   a refund     :", ask(down, "refund", "A-100", private=True))
    print("provider is down:", ask(all_down, "chat", "hi", private=True))
    print("   not private  :", ask(all_down, "chat", "hi", private=False))
    print("   10 s deadline:", ask(all_down, "chat", "hi", private=False, deadline=10))
    print("empty request   :", ask([big, small, other], "chat", "", private=True))

# BREAK IT: give `small` the right for refunds: may_do=frozenset({"chat", "refund"}). The refund gets an answer now. Which
# eval has shown that this is a good idea?
