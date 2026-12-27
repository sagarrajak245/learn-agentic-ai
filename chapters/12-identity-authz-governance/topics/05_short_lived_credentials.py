"""
FUNDAMENTALS - Short-lived credentials and secrets

Assume that every token gets stolen one day: from a log, a laptop, a partner. Then two questions count: how LONG does it
work, and how MUCH can it do? In August 2025, attackers used stolen OAuth tokens of the chat product Drift to copy data
from the Salesforce systems of many companies. The answer was to revoke all tokens of the application.

  * Access tokens live for minutes, not months. Get a new one when you need it.
  * REVOKE = make invalid now. A signed token stays valid until it expires, unless the service also checks a list. So:
    short life, plus a list of revoked IDs for emergencies.
  * The MODEL never sees a secret. Not in the prompt, not in a tool argument, not in a tool result. Your code adds the
    token to the request after the model has decided.
  * No secrets in Git, not even deleted ones. The history remembers them.
  * Print secrets safely: write a small class that hides the value in logs.

Read first:
  - Google, the Salesloft Drift incident: https://cloud.google.com/blog/topics/threat-intelligence/data-theft-salesforce-instances-via-salesloft-drift
  - OWASP, secrets management: https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html

Run:  python topics/05_short_lived_credentials.py
"""
import secrets

import _common  # noqa: F401


class Secret:
    """Shows itself only on purpose."""

    def __init__(self, value: str) -> None:
        self._value = value

    def reveal(self) -> str:
        return self._value

    def __repr__(self) -> str:  # used by print, f-strings and logs
        return "Secret(***)"


class TokenService:
    """`now` is given from outside, in minutes, so that the lesson does not have to wait."""

    def __init__(self) -> None:
        self.valid_until: dict[str, int] = {}
        self.revoked: set[str] = set()

    def issue(self, now: int, minutes: int) -> Secret:
        value = secrets.token_hex(16)
        self.valid_until[value] = now + minutes
        return Secret(value)

    def works(self, token: Secret, now: int) -> bool:
        value = token.reveal()
        return value not in self.revoked and now < self.valid_until.get(value, 0)


def stolen(service: TokenService, token: Secret, noticed_after: int | None) -> int:
    """The thief tries once per minute, for one day. How many calls work?"""
    calls = 0
    for minute in range(24 * 60):
        if minute == noticed_after:
            service.revoked.add(token.reveal())
        calls += service.works(token, minute)
    return calls


if __name__ == "__main__":
    print("calls of a thief in one day")
    for name, minutes, noticed in (("90 days, nobody notices", 90 * 24 * 60, None),
                                   ("90 days, revoked after 3 hours", 90 * 24 * 60, 180),
                                   ("5 minutes, nobody notices", 5, None)):
        service = TokenService()
        print(f"   {name:31} {stolen(service, service.issue(0, minutes), noticed):5}")

    token = TokenService().issue(0, 5)
    print("\nin a log:", {"tool": "refund", "token": token})

# BREAK IT: remove the method __repr__. Python now prints the object with its address in memory, and the value is still
# hidden. Then replace the class by a dataclass with a field `value`: the secret is in your log. Test what gets printed.
