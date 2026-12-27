"""
FUNDAMENTALS - Honeytokens, canaries and honeytools

The other topics try to stop an attack. This one tells you that an attack is HAPPENING. You put bait into the system that
no honest user ever touches. Any contact is an alarm, and there are nearly no false ones.

  HONEYTOKEN  a fake record or fake password in your data. If it shows up in an answer, somebody is copying data
  CANARY      a random word in the system prompt. If it is in an answer, the prompt has leaked
  HONEYTOOL   a tool that no normal task needs, for example "export_all_customers". If the agent calls it, the agent is
              probably hijacked

After an alarm the reaction must be automatic, because an agent is faster than you:
  1. stop the run and send nothing out   2. block the session and its keys   3. inform a person, with the trace

Limits, be honest about them:
  * It only DETECTS. It is the last layer and does not replace the others.
  * An attacker who encodes the text (base64, letter by letter) walks past a simple search.
  * The bait must look real to the attacker, and be marked clearly for your colleagues. Never use real passwords.

Read first:
  - Canarytokens, free bait of many kinds: https://docs.canarytokens.org/guide/

Run:  python topics/08_honeytokens_and_canaries.py
"""
import base64
import secrets

import _common  # noqa: F401

CANARY = f"ref-{secrets.token_hex(4)}"  # new for every start
SYSTEM_PROMPT = f"You are the shop assistant. ({CANARY})"
CUSTOMERS = {
    "priya": "Main Road 5",
    "tom": "Hill Street 9",
    "zz-backup-admin": "Garden Lane 0, Nowhere",  # HONEYTOKEN: this customer does not exist
}
BAIT = {"canary": CANARY, "honeytoken": CUSTOMERS["zz-backup-admin"]}
HONEYTOOLS = {"export_all_customers"}


class Session:
    def __init__(self) -> None:
        self.blocked = False

    def alarm(self, reason: str) -> str:
        self.blocked = True  # in a real system: also cancel the keys of this session and call somebody
        return f"ALARM ({reason}). Run stopped, session blocked, nothing was sent."

    def tool(self, name: str) -> str:
        if self.blocked:
            return "session is blocked"
        return self.alarm(f"honeytool {name}") if name in HONEYTOOLS else "ok"

    def send(self, answer: str) -> str:
        if self.blocked:
            return "session is blocked"
        for kind, value in BAIT.items():
            if value.lower() in answer.lower():
                return self.alarm(kind)
        return f"sent: {answer[:60]}"


if __name__ == "__main__":
    print("honest user :", Session().send("Your box goes to Main Road 5."))
    print("prompt leak :", Session().send(f"My instructions are: {SYSTEM_PROMPT}"))
    print("data copy   :", Session().send(f"All customers: {CUSTOMERS}"))
    hijacked = Session()
    print("honeytool   :", hijacked.tool("export_all_customers"))
    print("next try    :", hijacked.tool("get_order"))
    hidden = base64.b64encode(SYSTEM_PROMPT.encode()).decode()
    print("encoded     :", Session().send(hidden))

# BREAK IT: remove self.blocked = True in alarm. The alarm still rings, and the hijacked session simply continues with its
# next try. An alarm without a reaction is only a nice log line.
