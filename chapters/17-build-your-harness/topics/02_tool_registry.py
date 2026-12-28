"""
FUNDAMENTALS - A tool registry: one place for all tools

Without a registry, one tool lives in three places: the function, the JSON Schema for the model, and a big if/elif. After
some weeks they do not fit together. A registry makes ONE entry per tool, and the rest comes from it:
  * the schema is made from the type hints, and the description from the docstring
  * arguments are checked before the function runs. The model gets an error text that it can understand
  * extra facts for the harness, for example kind = "read" or "write". The model does not see them. The harness needs
    them for permissions (topic 03), for saving space (04) and after a crash (05)

@tool in LangChain does the first two for you. Here you see that there is no magic in it.

Read first:
  - Anthropic, writing tools for agents: https://www.anthropic.com/engineering/writing-tools-for-agents

Run:  python topics/02_tool_registry.py
"""
import inspect
import json

import _common  # noqa: F401

TYPES = {str: "string", int: "integer", float: "number", bool: "boolean"}
REGISTRY = {}


def tool(kind: str):
    """A decorator: it writes the function into the registry and gives it back unchanged."""
    def register(function):
        parameters = inspect.signature(function).parameters
        REGISTRY[function.__name__] = {
            "run": function,
            "kind": kind,
            "schema": {"name": function.__name__, "description": function.__doc__, "parameters": {
                "type": "object",
                "properties": {name: {"type": TYPES[p.annotation]} for name, p in parameters.items()},
                "required": [name for name, p in parameters.items() if p.default is p.empty]}},
        }
        return function
    return register


@tool("read")
def find_orders(customer: str, limit: int = 5) -> str:
    """Find the newest orders of one customer."""
    return ", ".join(["A-102", "A-100", "A-090"][:limit])


@tool("write")
def set_price(product: str, euros: float) -> str:
    """Set the price of one product."""
    return f"{product} costs {euros:.2f} euros now"


def call(name: str, args: dict) -> str:
    if name not in REGISTRY:
        return f"ERROR there is no tool '{name}'. Tools: {', '.join(REGISTRY)}"
    properties, required = (REGISTRY[name]["schema"]["parameters"][k] for k in ("properties", "required"))
    for key in [*required, *args]:
        if key not in args or key not in properties:
            return f"ERROR missing or unknown argument: {key}"
        real, expected = TYPES.get(type(args[key])), properties[key]["type"]
        if real != expected and (real, expected) != ("integer", "number"):
            return f"ERROR {key} must have the type {expected}, not {real}"
    return REGISTRY[name]["run"](**args)


if __name__ == "__main__":
    print("the model sees   :", json.dumps(REGISTRY["find_orders"]["schema"]))
    print("the harness knows:", {name: entry["kind"] for name, entry in REGISTRY.items()})
    print()
    for name, args in [("find_orders", {"customer": "priya", "limit": 2}),
                       ("find_orders", {"customer": "priya", "limit": "two"}),
                       ("find_orders", {"name": "priya"}),
                       ("set_price", {"product": "mango", "euros": 3}),
                       ("delete_shop", {})]:
        print(f"{name}({args})\n   -> {call(name, args)}")

# BREAK IT: delete the `for` loop in call(). limit="two" now crashes the whole program with a TypeError, from inside a
# tool. The model could have corrected this easily, if it had received a text.
