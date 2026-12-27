"""
FUNDAMENTALS - Structured output: data instead of prose

When code reads the answer, ask for data with a fixed shape. JSON SCHEMA is the standard way to describe the shape.
You rarely write it by hand: a Pydantic class creates the schema AND checks the reply.

  * Use Literal for fixed choices and Field for limits, so nonsense cannot pass.
  * Descriptions inside the schema are instructions to the model. Write them with care.
  * Make a field optional if the text may not contain it. A required field forces the model to invent a value.

A provider can force the reply to match the schema ("strict" mode). That guarantees the SHAPE, never the TRUTH: a
perfectly valid object can still say urgency 1 for an angry customer. Checking values stays your job.

If validation fails: send the error back and let the model try once more. Do not loop without a limit.

Read first:
  - Groq structured outputs: https://console.groq.com/docs/structured-outputs

Run:  python topics/02_structured_output.py
"""
import json
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from _common import get_llm


class Ticket(BaseModel):
    category: Literal["billing", "delivery", "other"]
    urgency: int = Field(ge=1, le=5, description="5 = customer is about to leave")
    order_id: str | None = Field(default=None, description="like A-100, null if not mentioned")


def parse_with_one_retry(replies) -> Ticket | None:
    """`replies` is a function: give it the last error (or None) and it returns the model's raw text."""
    error = None
    for attempt in (1, 2):
        try:
            return Ticket.model_validate_json(replies(error))
        except ValidationError as e:
            # Short and specific, so the model can repair it.
            error = "; ".join(f"{'.'.join(map(str, d['loc']))}: {d['msg']}" for d in e.errors())
            print(f"attempt {attempt} rejected -> {error}")
    return None  # the caller must handle this, for example by giving the ticket to a person


def fake_replies(error: str | None) -> str:
    """First reply is wrong in two ways, the second one is repaired."""
    if error is None:
        return '{"category": "shipping", "urgency": 9, "order_id": "A-100"}'
    return '{"category": "delivery", "urgency": 5, "order_id": "A-100"}'


if __name__ == "__main__":
    print("schema:", json.dumps(Ticket.model_json_schema()["properties"]["category"]))
    print("result:", parse_with_one_retry(fake_replies))

    if llm := get_llm():
        # The short way: LangChain sends the schema and returns a checked Ticket.
        smart = llm.with_structured_output(Ticket, method="json_schema", strict=True)
        print("Groq  :", smart.invoke("My parcel A-100 is a week late. Fix it today or I cancel everything!"))
        print("Groq  :", smart.invoke("Do you sell gift cards?"))

# BREAK IT: change the category type to str and delete ge=1, le=5. The bad first reply is accepted at once:
# category "shipping" and urgency 9 go straight into your system.
