"""
FUNDAMENTALS - Context is not just conversation history

CONTEXT is everything the model can see in ONE call. The chat history is only one part of it:
    instructions + tool definitions + known facts + retrieved documents + history + the new question
The model remembers nothing between calls. If something is not in this call, it does not exist for the model.

So keep two things apart:
  * STATE   = everything your app knows (big, lives in the graph state or a database)
  * CONTEXT = the small part you choose to show the model for this one step
Context engineering is writing the function that turns state into context. Different steps need different
context, so a graph usually has one such function per LLM node.

Read first:
  - Anthropic, effective context engineering: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents

Run:  python topics/01_context_is_not_history.py
"""
from langchain_core.messages import HumanMessage, SystemMessage

from _common import tokens

# STATE: everything the app knows. Nobody says the model must see all of it.
state = {
    "customer": {"name": "Priya", "plan": "pro", "card_last4": "4242", "internal_risk_score": 17},
    "order": {"id": "A-100", "status": "delayed", "eta": "Friday"},
    "docs": {
        "delays": "If an order is more than 3 days late, offer free express shipping.",
        "returns": "Returns are free within 30 days. " * 20,  # long, and useless for this question
    },
    "history": ["user: hi", "assistant: Hello! How can I help?"] * 15,  # small talk
    "question": "Where is my order?",
}


def context_for_classifier(s: dict) -> list:
    """This step only picks a topic. It needs the question and nothing else."""
    return [SystemMessage("Reply with one word: delays or returns."), HumanMessage(s["question"])]


def context_for_answer(s: dict) -> list:
    """This step needs the order and the ONE matching document. Not the card, not the risk score."""
    facts = f"Customer: {s['customer']['name']}\nOrder: {s['order']}\nPolicy: {s['docs']['delays']}"
    return [SystemMessage("You are a support agent. Use only the facts given."),
            SystemMessage(facts),
            HumanMessage(s["question"])]


def context_dump_everything(s: dict) -> list:
    """The lazy version: paste the whole state into the prompt."""
    return [SystemMessage("You are a support agent."), HumanMessage(str(s))]


if __name__ == "__main__":
    for build in (context_for_classifier, context_for_answer, context_dump_everything):
        messages = build(state)
        leaked = "internal_risk_score" in str(messages)
        print(f"{build.__name__:26} ~{tokens(messages):4} tokens | internal data visible to the model: {leaked}")

# BREAK IT: in context_for_answer, replace {s['order']} with {s['customer']}. The internal score now reaches the
# model, and the order status is gone, so no model could answer the question however good it is.
