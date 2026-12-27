"""
FUNDAMENTALS - Agent identity and user identity

Chapter 6 asked "who is the USER?". An agent adds a second question: "which AGENT is acting?". You need both answers for
every action. There are three ways to run an agent:

  SHARED ACCOUNT   the agent uses one strong key for everything. Easy, and dangerous: the log shows only the key
  IMPERSONATION    the agent uses the login of the user. The log says "Priya did it", although it was software
  DELEGATION       the token names both: "refund-agent, on behalf of Priya". This is what you want

And one more case: an agent WITHOUT a user, for example a nightly job. It works with its own identity and its own small
rights. Never let it borrow the login of the employee who wrote it. That person leaves one day, and the key stays.

Every agent gets its own identity. If five agents share one key, you cannot stop one of them without stopping all.

Read first:
  - RFC 8693, delegation and impersonation: https://www.rfc-editor.org/rfc/rfc8693
  - Microsoft Entra Agent ID, an example of a product: https://learn.microsoft.com/en-us/entra/agent-id/

Run:  python topics/01_agent_identity.py
"""
import _common  # noqa: F401

# What really happened: (agent, user, action)
REALITY = [
    ("refund-agent", "priya", "refund 40"),
    ("mail-agent", "priya", "send email"),
    ("refund-agent", "tom", "refund 900"),
    ("night-job", None, "delete old files"),
    (None, "priya", "refund 15"),  # Priya herself, by hand
]


def log_line(mode: str, agent: str | None, user: str | None) -> str:
    """What the log of the shop system can show in each mode."""
    if agent is None:
        return f"{user}"
    if mode == "shared account":
        return "api-key-1"
    if mode == "impersonation":
        return user or "employee who wrote the job"
    return f"{agent} for {user}" if user else agent


if __name__ == "__main__":
    for mode in ("shared account", "impersonation", "delegation"):
        print(mode)
        lines = [log_line(mode, agent, user) for agent, user, _ in REALITY]
        for line, (_, _, action) in zip(lines, REALITY):
            print(f"   {line:28} {action}")
        by_agent = sum("refund-agent" in line for line in lines)
        print(f"   -> 'What did refund-agent do?' finds {by_agent} of 2 actions\n")

# BREAK IT: give the night-job the user "sam" instead of None and look at "delegation". The log now says that Sam deleted
# the files, and Sam was asleep. Do not invent a user if there is none.
