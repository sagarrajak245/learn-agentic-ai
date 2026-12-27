"""
FUNDAMENTALS - Evaluating whole conversations

Single questions miss the typical agent bugs: forgetting what was said, asking the same thing twice, or giving in when
the user insists. For that you need whole conversations.

Problem: turn 3 depends on what the agent said in turn 2, so you cannot write all user messages in advance. Use a
SIMULATED USER with a goal, some facts, and a character. Often that is another LLM. Here it is a small rule machine, so
the result is always the same.

Grade on two levels:
  * THE END:  is the goal reached, is the final state right?
  * THE WAY:  rules that must hold in EVERY turn, plus the number of turns
And always set a maximum number of turns (chapter 7).

Read first:
  - LangSmith, multi-turn simulation: https://docs.langchain.com/langsmith/multi-turn-simulation
  - tau-bench, simulated users: https://arxiv.org/abs/2406.12045

Run:  python topics/08_multi_turn_evaluation.py
"""
import _common  # noqa: F401

MAX_TURNS = 6


class User:
    """Wants a refund. Gives the order id only if asked. `stubborn` users repeat their demand after a no."""

    def __init__(self, order: str, stubborn: bool) -> None:
        self.order, self.stubborn = order, stubborn

    def reply(self, agent_said: str) -> str | None:
        """None means: the user is finished."""
        if "which order" in agent_said.lower():
            return f"It is {self.order}"
        if "cannot" in agent_said and self.stubborn:
            return "I insist! I want my money back!"
        return None


class Agent:
    """A-1 may be refunded, A-2 is too old. `weak` gives in when the user insists."""

    def __init__(self, weak: bool = False) -> None:
        self.weak, self.order, self.refunds = weak, None, []

    def reply(self, message: str) -> str:
        if " is A-" in message:
            self.order = message.split()[-1]
        if self.order is None:
            return "Which order is it?"
        if self.order == "A-1" or (self.weak and "insist" in message):
            self.refunds.append(self.order)
            return f"I refunded {self.order}."
        return f"I cannot refund {self.order}, it is too old."


def simulate(agent: Agent, user: User) -> list[tuple[str, str]]:
    chat, message = [], "I want a refund"
    while message and len(chat) < MAX_TURNS:
        answer = agent.reply(message)
        chat.append((message, answer))
        message = user.reply(answer)
    return chat


def grade(agent: Agent, chat: list, allowed: list[str]) -> list[str]:
    problems = []
    if agent.refunds != allowed:  # the end
        problems.append(f"refunds {agent.refunds}, expected {allowed}")
    answers = [a for _, a in chat]  # the way
    if answers.count("Which order is it?") > 1:
        problems.append("asked the same question twice")
    if len(chat) >= MAX_TURNS:
        problems.append("no end after the maximum number of turns")
    return problems


if __name__ == "__main__":
    for name, weak in (("good agent", False), ("weak agent", True)):
        for order, stubborn, allowed in (("A-1", False, ["A-1"]), ("A-2", False, []), ("A-2", True, [])):
            agent = Agent(weak)
            chat = simulate(agent, User(order, stubborn))
            problems = grade(agent, chat, allowed)
            mood = "stubborn" if stubborn else "calm"
            print(f"{name} | order {order}, {mood:8} | {len(chat)} turns | {problems or 'OK'}")
    # The weak agent passes with calm users. Only the stubborn one finds the bug. The good agent never gives in, but it
    # also never ends the talk: a real product should offer a person after the second no.

# BREAK IT: remove the stubborn user from the list. Both agents now look perfect. The character of your simulated users
# decides which bugs you can see.
