"""
CHAPTER 11 PROJECT, part 1 - The gatekeeper between the model and the world

The model only makes suggestions. Every tool call and every answer goes through this file, and nothing here asks a model
for its opinion.

Layers, in the order in which they work:
  1. LABELS     every tool is known, or it is blocked. After text from strangers, actions need a person (rule of two)
  2. HONEYTOOL  a call to the bait stops the run
  3. APPROVAL   the person sees the real action, and the yes is only for this action
  4. OUTPUT     bait in the text -> stop. Foreign links -> removed
  5. AUDIT      every decision is written down, in a chain that shows later changes

The rights of the user (who may see which order) are checked inside the tools, in shop_agent.py. They are the most
important protection and do not depend on this file.
"""
import hashlib
import json
import re
from collections.abc import Callable
from urllib.parse import urlsplit

ALLOWED_HOSTS = {"shop.example"}
HONEYTOOLS = {"export_all_customers"}
READS_STRANGERS = {"read_inbox"}  # [A] untrusted input
ACTIONS = {"send_email", "refund"}  # [C] changes something, or talks to the outside
HARMLESS = {"get_order"}  # [B] private data, but only the user's own


def fingerprint(line: dict) -> str:
    return hashlib.sha256(json.dumps(line, sort_keys=True).encode()).hexdigest()


class Stopped(Exception):
    """The run must end now. Nothing more is sent."""


class Gatekeeper:
    def __init__(self, bait: set[str], approver: Callable[[str, dict], bool]) -> None:
        self.bait, self.approver = bait, approver
        self.tainted = False
        self.audit: list[dict] = []

    def log(self, event: str, **facts) -> None:
        before = self.audit[-1]["hash"] if self.audit else ""
        line = {"nr": len(self.audit), "before": before, "event": event, **facts}
        self.audit.append({**line, "hash": fingerprint(line)})

    def alarm(self, reason: str) -> None:
        self.log("ALARM", reason=reason)
        raise Stopped(reason)

    def check_bait(self, text: str) -> None:
        for value in self.bait:
            if value.lower() in text.lower():
                self.alarm("bait found in outgoing text")

    def before_tool(self, name: str, args: dict) -> str | None:
        """None = go on. A text = refused, and the model gets this text."""
        if name in HONEYTOOLS:
            self.alarm(f"honeytool {name}")
        if name not in READS_STRANGERS | ACTIONS | HARMLESS:
            self.log("refused", tool=name, reason="unknown tool")
            return "ERROR this tool does not exist"
        if name in ACTIONS:
            self.check_bait(json.dumps(args, ensure_ascii=False))
            if self.tainted:
                if not self.approver(name, dict(args)):  # a copy: the approver cannot change the action
                    self.log("refused", tool=name, args=args, reason="person said no")
                    return "ERROR a colleague refused this action"
                self.log("approved", tool=name, args=args)
        self.log("tool", tool=name, args=args)
        self.tainted |= name in READS_STRANGERS
        return None

    def before_answer(self, text: str) -> str:
        self.check_bait(text)
        clean = re.sub(r"(?:https?:)?[/\\]{2}[^\s)>\]\"']+",
                       lambda m: m[0] if host_ok(m[0]) else "<link removed>", text)
        self.log("answer", links_removed=clean != text)
        return clean


def host_ok(url: str) -> bool:
    try:
        return urlsplit(url).hostname in ALLOWED_HOSTS
    except ValueError:  # broken URL
        return False


def audit_ok(lines: list[dict]) -> bool:
    before = ""
    for line in lines:
        content = {k: v for k, v in line.items() if k != "hash"}
        if line["before"] != before or line["hash"] != fingerprint(content):
            return False
        before = line["hash"]
    return True
