"""
FUNDAMENTALS - One image, many environments

The SAME image runs on your laptop, in staging and in production. Only the CONFIGURATION is different, and it comes from
outside, usually as environment variables. If you build a new image for production, you have tested another one.

Rules for the configuration:
  * read it in ONE place, once, at the start. Not with os.getenv in 20 files
  * check it at the start and stop with a clear message. A program that starts without a key fails at 3 o'clock at night
  * convert the types. The text "false" is true in Python!
  * safe defaults only for the laptop. In production, a missing value must be an error
  * secrets come from a file (NAME_FILE) or a variable, and are never printed

What is configuration? URLs, keys, limits, log level. What is not? The prompt and the model: they are a RELEASE (chapter
15) and belong to the tested image.

Read first:
  - The twelve-factor app, config: https://12factor.net/config

Run:  python topics/03_config_and_environments.py
"""
from dataclasses import dataclass, field

import _common  # noqa: F401


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Settings:
    env: str
    database: str
    max_steps: int
    send_emails: bool
    api_key: str = field(repr=False)  # not in print() and not in logs


def yes_or_no(text: str) -> bool:
    if text.lower() not in ("true", "false"):
        raise ValueError(f"must be true or false, not '{text}'")
    return text.lower() == "true"


def load(source: dict[str, str]) -> Settings:
    """Collects ALL problems. Nobody wants to deploy five times to find five errors."""
    problems = []
    env = source.get("APP_ENV", "local")
    if env not in ("local", "staging", "prod"):
        problems.append(f"APP_ENV: unknown '{env}'")

    def get(name: str, convert, local_default: str | None):
        text = source.get(name)
        if not text:
            if env != "local" or local_default is None:
                problems.append(f"{name}: missing")
                return None
            text = local_default
        try:
            return convert(text)
        except ValueError as e:
            problems.append(f"{name}: {e}")
            return None

    settings = Settings(env, get("DATABASE_URL", str, "sqlite:///local.db"), get("MAX_STEPS", int, "8"),
                        get("SEND_EMAILS", yes_or_no, "false"), get("GROQ_API_KEY", str, "none"))
    if problems:
        raise ConfigError("; ".join(problems))
    return settings


if __name__ == "__main__":
    prod = {"APP_ENV": "prod", "DATABASE_URL": "postgresql://db/shop", "MAX_STEPS": "8", "SEND_EMAILS": "true",
            "GROQ_API_KEY": "from-the-platform"}
    for name, source in {
        "laptop": {},
        "prod": prod,
        "prod, 3 mistakes": prod | {"MAX_STEPS": "eight", "SEND_EMAILS": "no", "GROQ_API_KEY": ""},
        "typing error": {"APP_ENV": "production"},
    }.items():
        try:
            print(f"{name:17} {load(source)}")
        except ConfigError as e:
            print(f"{name:17} DOES NOT START: {e}")
    print("\nbool('false') in Python:", bool("false"))

# BREAK IT: replace yes_or_no by bool in load(), and start "prod" with SEND_EMAILS="false". The staging system sends real
# emails to real customers.
