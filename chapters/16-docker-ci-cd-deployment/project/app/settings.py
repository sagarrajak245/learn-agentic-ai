"""All configuration, read and checked once at the start (topic 03)."""
import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Settings:
    db_host: str
    redis_url: str
    step_seconds: float
    version: str
    db_password: str = field(repr=False)
    groq_api_key: str = field(repr=False)


def load(env: Mapping[str, str] = os.environ) -> Settings:
    problems = []

    def secret(name: str) -> str:
        path = env.get(f"{name}_FILE")
        try:
            return (Path(path).read_text(encoding="utf-8") if path else env.get(name, "")).strip()
        except OSError:
            problems.append(f"{name}_FILE: cannot read {path}")
            return ""

    password = secret("DB_PASSWORD")
    if not password:
        problems.append("DB_PASSWORD: missing")
    try:
        step_seconds = float(env.get("STEP_SECONDS", "2"))
        if not 0 <= step_seconds <= 30:  # must be shorter than stop_grace_period and the lease
            problems.append("STEP_SECONDS: must be between 0 and 30")
    except ValueError:
        step_seconds = 0
        problems.append("STEP_SECONDS: must be a number")
    if problems:
        raise ConfigError("; ".join(problems))
    return Settings(env.get("DB_HOST", "localhost"), env.get("REDIS_URL", "redis://localhost:6379/0"), step_seconds,
                    env.get("APP_VERSION", "dev"), password, secret("GROQ_API_KEY"))
