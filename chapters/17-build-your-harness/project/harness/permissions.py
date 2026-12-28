"""
PERMISSIONS - rules in code, not in the prompt. The model can be talked into something, this file cannot.

Order: deny, then ask, then allow. No rule fits: ask. So a forgotten rule costs one question and not one accident.

One rule is special: after the model has read text from strangers (the inbox), every change needs a person, also the
changes that are normally allowed. This is the "rule of two" from chapter 11.
"""
from dataclasses import dataclass
from fnmatch import fnmatchcase


@dataclass(frozen=True)
class Rule:
    decision: str  # deny, ask or allow
    tool: str
    path: str = "*"

    def fits(self, tool: str, path: str) -> bool:
        return fnmatchcase(tool, self.tool) and fnmatchcase(path, self.path)


class Permissions:
    def __init__(self, rules: list[Rule], strangers: str = "") -> None:
        self.rules, self.strangers = rules, strangers

    def from_strangers(self, args: dict) -> bool:
        return bool(self.strangers) and fnmatchcase(args.get("path", "").lower(), self.strangers)

    def decide(self, tool: str, kind: str, args: dict, tainted: bool) -> tuple[str, str]:
        warning = "the model has read text from strangers" if tainted and kind != "read" else ""
        path = args.get("path", "").lower()  # Windows: POLICY.md and policy.md are the same file
        for decision in ("deny", "ask", "allow"):
            for rule in self.rules:
                if rule.decision == decision and rule.fits(tool, path):
                    if decision == "allow" and warning:
                        return "ask", warning
                    return decision, f"rule {decision} {rule.tool} {rule.path}"
        return "ask", warning or "no rule for this"
