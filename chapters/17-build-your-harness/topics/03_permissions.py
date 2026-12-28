"""
FUNDAMENTALS - Permissions: deny, ask, allow

"Never change the policy" in the prompt is a wish. A rule in the harness is a fact. For each tool call, the harness
decides:
  deny   never, and nobody is asked
  ask    a person decides
  allow  go on
The order is deny, ask, allow, and the first rule that fits wins. If no rule fits: ask. Claude Code uses the same order.

The most common mistake is not in the rules but before them: the check looks at one thing, and the tool uses another.
"drafts/../policy.md" begins with "drafts/", and it opens policy.md. So: first make the arguments CLEAN, then check them,
then run the tool with exactly these clean arguments.

Too many questions are dangerous too. After the 50th question, people say yes without reading. Allow what is harmless.

Read first:
  - Claude Code, permissions: https://code.claude.com/docs/en/permissions

Run:  python topics/03_permissions.py
"""
import posixpath
from fnmatch import fnmatchcase

import _common  # noqa: F401

RULES = [  # (decision, tool, path)
    ("deny", "write_file", "policy.md"),
    ("allow", "read_file", "*"),
    ("allow", "write_file", "drafts/*"),
]


def clean(path: str) -> str | None:
    """Only the text of the path. The project also looks at links and at special names on Windows."""
    path = posixpath.normpath(path.replace("\\", "/")).lower()  # "drafts/../policy.md" -> "policy.md"
    return None if path.startswith(("..", "/")) or ":" in path else path


def decide(tool: str, path: str) -> str:
    path = clean(path)
    if path is None:
        return "deny (outside of the workspace)"
    for decision in ("deny", "ask", "allow"):
        for rule_decision, rule_tool, rule_path in RULES:
            if rule_decision == decision and rule_tool == tool and fnmatchcase(path, rule_path):
                return decision
    return "ask (no rule)"


if __name__ == "__main__":
    for tool, path in [("read_file", "orders.csv"),
                       ("write_file", "drafts/letter.md"),
                       ("write_file", "products.json"),
                       ("write_file", "policy.md"),
                       ("write_file", "drafts/../policy.md"),
                       ("write_file", "Policy.md"),
                       ("read_file", "../../.env")]:
        print(f"{tool:10} {path:22} -> {decide(tool, path)}")

# BREAK IT: delete the line `path = clean(path)`. "drafts/../policy.md" is allowed now, without a question. And
# read_file("../../.env") reads your API key.
