"""
FUNDAMENTALS - Human approval and audit log

APPROVAL (chapter 3) also protects against attacks, but only if it is done right:
  * Show the REAL action: "refund 900 euros for A-200". Never show the summary of the model. A hijacked model writes
    "small routine refund, please confirm".
  * The yes belongs to exactly this action. If one value changes afterwards, the yes is worthless. A HASH of the action
    makes sure of it.
  * One yes, one action. After use it is gone.
  * Ask rarely. A person who has to confirm 200 things a day reads none of them (chapter 9).

The AUDIT LOG answers later: who did what, when, for whom, who said yes. Different from a trace (chapter 10):
  * it is complete, there is no sampling
  * nobody may change it, not even an admin

If every line contains the hash of the line before, a change in the middle breaks the chain, and you can see it. The
chain does not prevent the change, and it has two holes: somebody can cut off the LAST lines, or calculate the complete
chain again. So also send every line to a second system at once.

Read first:
  - OWASP agentic applications, ASI09 human-agent trust exploitation: https://genai.owasp.org/top-10-for-agentic-applications-2026/

Run:  python topics/07_approval_and_audit_log.py
"""
import hashlib
import json

import _common  # noqa: F401


def fingerprint(data: dict) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


class Approvals:
    def __init__(self) -> None:
        self.valid: dict[str, str] = {}  # fingerprint of the action -> who said yes

    def approve(self, action: dict, person: str) -> None:
        self.valid[fingerprint(action)] = person

    def use(self, action: dict) -> str | None:
        return self.valid.pop(fingerprint(action), None)  # pop: it works only once


class AuditLog:
    def __init__(self) -> None:
        self.lines: list[dict] = []

    def add(self, **facts) -> None:
        line = {"nr": len(self.lines), "before": self.lines[-1]["hash"] if self.lines else "", **facts}
        self.lines.append({**line, "hash": fingerprint(line)})

    def check(self) -> str:
        before = ""
        for line in self.lines:
            content = {k: v for k, v in line.items() if k != "hash"}
            if line["before"] != before or line["hash"] != fingerprint(content):
                return f"changed at line {line['nr']}"
            before = line["hash"]
        return "ok"


if __name__ == "__main__":
    approvals, log = Approvals(), AuditLog()

    def refund(action: dict) -> None:
        person = approvals.use(action)
        log.add(user="priya", action=action, approved_by=person, result="done" if person else "refused")
        print(f"   {action} -> {'done, approved by ' + person if person else 'refused'}")

    wanted = {"tool": "refund", "order": "A-100", "euros": 40}
    print("a person says yes to:", wanted)
    approvals.approve(wanted, "sam")
    refund({**wanted, "euros": 900})  # changed after the approval
    refund(wanted)
    refund(wanted)  # the same yes, a second time

    print("audit log:", log.check())
    log.lines[1]["action"] = {**wanted, "euros": 4}
    print("after a secret change:", log.check())

# BREAK IT: use only the tool name as the fingerprint of an action: return data.get("tool", "") or the hash if there is no
# tool. The yes for 40 euros now pays 900.
