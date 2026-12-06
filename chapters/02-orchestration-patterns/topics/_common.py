"""
Tiny helper shared by the topic scripts in this chapter (not a lesson itself).

get_llm_reply(prompt):
  - If GROQ_API_KEY is set in the level-1 .env -> calls Groq (model from LLM_MODEL, e.g. openai/gpt-oss-120b)
  - If not -> returns a canned fake answer, so every script still runs offline with no key.
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Windows consoles default to cp1252; model replies may contain other characters.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# .env lives at the level-1 folder root: topics -> chapter -> chapters -> level-1
load_dotenv(Path(__file__).resolve().parents[3] / ".env")


def llm_is_live() -> bool:
    return bool(os.getenv("GROQ_API_KEY"))


def get_llm_reply(prompt: str) -> str:
    if not llm_is_live():
        return f"[fake-llm reply to: {prompt[:40]}...]"
    from langchain_groq import ChatGroq

    llm = ChatGroq(model=os.getenv("LLM_MODEL", "openai/gpt-oss-120b"), temperature=0)
    return llm.invoke(prompt).content
