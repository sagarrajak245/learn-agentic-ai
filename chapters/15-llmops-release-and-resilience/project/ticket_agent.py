"""
CHAPTER 15 PROJECT, part 1 - The agent and its releases

The agent sorts support tickets: which team, and is it urgent? One LLM call per ticket.
A release is one file in releases/. Prompt, model and settings are in it, and nothing else changes the behaviour.

Offline, a scripted model stands in for the LLM. It "reads" the prompt in a very simple way: if a rule is missing in the
prompt, the scripted model does not follow it. So a bad prompt gives bad answers here too.
"""
import hashlib
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

RELEASES = Path(__file__).parent / "releases"
TEAMS = {"money", "delivery", "account", "other"}


@dataclass(frozen=True)
class Release:
    name: str
    model: str
    reasoning_effort: str
    prompt: str

    @property
    def fingerprint(self) -> str:
        """Made from the content. If somebody edits the file after the tests, it is another fingerprint."""
        return hashlib.sha256(f"{self.model}|{self.reasoning_effort}|{self.prompt}".encode()).hexdigest()[:8]


def load(name: str) -> Release:
    path = RELEASES / f"{name}.json"
    if not re.fullmatch(r"[\w-]+", name) or not path.exists():
        known = ", ".join(p.stem for p in sorted(RELEASES.glob("*.json")))
        raise SystemExit(f"unknown release '{name}'. There are: {known}")
    data = json.loads(path.read_text(encoding="utf-8"))
    return Release(name, data["model"], data["reasoning_effort"], data["prompt"])


@dataclass(frozen=True)
class Answer:
    team: str
    urgent: bool


def parse(text: str) -> Answer:
    """The model can write anything. Only a correct answer comes through."""
    data = json.loads(text)
    if not isinstance(data, dict) or data.get("team") not in TEAMS or not isinstance(data.get("urgent"), bool):
        raise ValueError(f"wrong answer: {text[:80]}")
    return Answer(data["team"], data["urgent"])


def sort_ticket(release: Release, text: str, live: bool = False) -> Answer:
    return parse(_groq(release, text) if live else _scripted(release, text))


def _groq(release: Release, text: str) -> str:
    from groq import Groq

    reply = Groq(max_retries=4, timeout=20).chat.completions.create(  # waits as long as `retry-after` says
        model=release.model, reasoning_effort=release.reasoning_effort, temperature=0, max_completion_tokens=500,
        response_format={"type": "json_object"},
        messages=[{"role": "system", "content": release.prompt}, {"role": "user", "content": text}])
    return reply.choices[0].message.content or ""


WORDS = {  # team -> words in tickets, English and German
    "money": ("refund", "invoice", "charged", "rechnung", "geld"),
    "delivery": ("late", "crushed", "arrived", "paket", "kaputt"),
    "account": ("log in", "address", "passwort", "adresse"),
}
GERMAN = ("ich", "mein", "meine", "das", "ist")


def _scripted(release: Release, text: str) -> str:
    prompt, low = release.prompt.lower(), text.lower()
    words = re.findall(r"\w+", low)
    if "only english" in prompt and any(w in GERMAN for w in words):
        return json.dumps({"team": "other", "urgent": False})
    team = next((t for t, known in WORDS.items() if any(w in low for w in known)), "other")
    if "refunds, invoices" not in prompt and "invoice" in low:
        team = "account"  # without the description of the teams, it has to guess
    sick = any(w in low for w in ("allergy", "sick", "allergie", "schlecht"))
    if sick and "allergy" in prompt:
        return json.dumps({"team": "other", "urgent": True})
    return json.dumps({"team": team, "urgent": "never ordered" in low and "without permission" in prompt})


def has_key() -> bool:
    return bool(os.getenv("GROQ_API_KEY"))
