"""
TOOL REGISTRY - one list of all tools. A normal Python function becomes a tool with @registry.tool("read").

The registry
  * writes the JSON Schema for the model from the type hints, so that schema and code cannot be different
  * cleans and checks the arguments BEFORE the permission check. "drafts/../policy.md" becomes "policy.md"
  * turns errors into text for the model, and cuts results that are too long

kind: "read" changes nothing, so it can be repeated. "write" changes something.
"""
import inspect
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

TYPES = {str: "string", int: "integer", float: "number", bool: "boolean"}
MAX_RESULT = 4000  # characters
DEVICES = re.compile(r"(con|prn|aux|nul|com\d|lpt\d)(\..*)?", re.I)  # Windows: "con" is the keyboard, not a file


class ToolError(Exception):
    """An error that the model may read and can correct."""


@dataclass(frozen=True)
class Tool:
    run: Callable[..., str]
    kind: str
    schema: dict


def clean_path(root: Path, text: str) -> str:
    """The one true name of a file inside `root`. Everything strange is refused, not repaired."""
    parts = text.replace("\\", "/").split("/")
    # Only simple names. Windows would also open "policy.md." or "policy.md::$DATA" as policy.md
    if not re.fullmatch(r"[\w\-./\\ ]+", text) or any(p.endswith((".", " ")) and p not in {".", ".."} for p in parts):
        raise ToolError("use a simple relative path like drafts/letter.md")
    if any(DEVICES.fullmatch(p) for p in parts):
        raise ToolError("this name is reserved")
    root = root.resolve()
    full = (root / text.replace("\\", "/")).resolve()  # removes "..", and follows links
    if not full.is_relative_to(root):
        raise ToolError("this path is outside of the workspace")
    return full.relative_to(root).as_posix()


class Registry:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.tools: dict[str, Tool] = {}

    def tool(self, kind: str) -> Callable:
        def register(function: Callable[..., str]) -> Callable[..., str]:
            parameters = inspect.signature(function).parameters
            self.tools[function.__name__] = Tool(function, kind, {
                "type": "object",
                "properties": {name: {"type": TYPES[p.annotation]} for name, p in parameters.items()},
                "required": [name for name, p in parameters.items() if p.default is p.empty],
                "additionalProperties": False,
            })
            return function
        return register

    def schemas(self) -> list[dict]:
        return [{"type": "function", "function": {
            "name": name, "description": inspect.getdoc(tool.run), "parameters": tool.schema}}
            for name, tool in self.tools.items()]

    def kind(self, name: str) -> str:
        return self.tools[name].kind if name in self.tools else "write"  # unknown: be careful

    def clean(self, name: str, args: dict | None) -> dict:
        if name not in self.tools:
            raise ToolError(f"there is no tool '{name}'. Tools: {', '.join(self.tools)}")
        if not isinstance(args, dict):
            raise ToolError("the arguments are not a JSON object")
        schema = self.tools[name].schema
        wrong = [k for k in schema["required"] if k not in args] + [k for k in args if k not in schema["properties"]]
        if wrong:
            raise ToolError(f"missing or unknown arguments: {', '.join(wrong)}")
        for key, value in args.items():
            expected = schema["properties"][key]["type"]
            real = TYPES.get(type(value))
            if real != expected and not (expected == "number" and real == "integer"):
                raise ToolError(f"{key} must have the type {expected}")
        return {k: clean_path(self.root, v) if k == "path" else v for k, v in args.items()}

    def run(self, name: str, args: dict) -> str:
        try:
            text = str(self.tools[name].run(**args))
        except ToolError as e:
            return f"ERROR {e}"
        except (OSError, ValueError) as e:  # no such file, not a text file ... The type is enough for the model
            return f"ERROR {type(e).__name__}"
        return text if len(text) <= MAX_RESULT else text[:MAX_RESULT] + "\n[cut, the result was too long]"
