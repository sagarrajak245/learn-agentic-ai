"""
FUNDAMENTALS - Check what goes into a tool and what comes out

ARGUMENTS were written by a model, so treat them like input from a stranger. Two levels:
  1. shape:    right type, right format (Pydantic does this)
  2. business: does the order exist? is the amount allowed? (only your code knows)

ERRORS are prompts. The model reads them and tries again, so say what is wrong and what to do. Compare:
    "KeyError: 'A100'"      vs      "No order 'A100'. Ids look like A-100. Use orders_search if you do not know it."
Never send a raw traceback: it wastes tokens and may show internals.

RESULTS also need care before they go into the context:
  * keep only the useful fields        * cut long results, and SAY that you cut them
  * do not pass on secrets             * text written by other people may contain instructions (Ch 11)
Claude Code, for example, limits a tool response to 25,000 tokens by default.

Read first:
  - Anthropic, writing tools for agents: https://www.anthropic.com/engineering/writing-tools-for-agents

Run:  python topics/04_validate_arguments_and_results.py
"""
from pydantic import BaseModel, Field, ValidationError

import _common  # noqa: F401

ORDERS = {"A-100": {"status": "late", "paid": 90, "card_token": "tok_secret", "events": [f"scan {n}" for n in range(500)]}}
MAX_EVENTS = 3


class RefundArgs(BaseModel):
    order_id: str = Field(pattern=r"^[A-Z]-\d+$", description="like A-100")
    amount: float = Field(gt=0)


def refund(raw_args: dict) -> str:
    """Always returns text for the model, good or bad. It never raises for a mistake of the model."""
    try:
        args = RefundArgs(**raw_args)  # level 1: shape
    except ValidationError as e:
        problems = "; ".join(f"{d['loc'][0]}: {d['msg']}" for d in e.errors())
        return f"ERROR wrong arguments. {problems}. Fix them and call again."
    order = ORDERS.get(args.order_id)  # level 2: business rules
    if order is None:
        return f"ERROR no order {args.order_id}. Ask the user for the id, do not guess."
    if args.amount > order["paid"]:
        return f"ERROR the refund can be at most {order['paid']}, because that is what was paid."
    return f"OK refunded {args.amount:g}"


def get_order(order_id: str) -> dict:
    """Clean the result: chosen fields only, a short list, and a note about what is missing."""
    order = ORDERS[order_id]
    return {
        "status": order["status"],
        "paid": order["paid"],
        "last_events": order["events"][-MAX_EVENTS:],
        "note": f"showing {MAX_EVENTS} of {len(order['events'])} events",
    }


if __name__ == "__main__":
    for args in ({"order_id": "100", "amount": "a lot"}, {"order_id": "B-7", "amount": 5},
                 {"order_id": "A-100", "amount": 5000}, {"order_id": "A-100", "amount": 40}):
        print(f"{str(args):43} -> {refund(args)}")
    print("\nraw result   :", len(str(ORDERS["A-100"])), "characters, with the card token")
    print("clean result :", get_order("A-100"))

# BREAK IT: delete the `if args.amount > order["paid"]` check and its return. 5000 is refunded for a 90 euro order: the
# arguments had a perfect shape. A schema cannot know your business rules.
