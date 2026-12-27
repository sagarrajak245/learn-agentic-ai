"""
Tiny helpers shared by the topic scripts in this chapter (not a lesson itself).

tokens(messages)      -> an ESTIMATE of the token count (about 4 characters per token). Good enough to make
                         decisions, not for billing. The exact number comes back with every real reply.
get_llm_reply(prompt) -> Groq if GROQ_API_KEY is set, otherwise the `fake` text, so scripts run offline.
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages.utils import count_tokens_approximately

# Windows consoles default to cp1252; model replies may contain other characters.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# .env lives at the level-1 folder root: topics -> chapter -> chapters -> level-1
load_dotenv(Path(__file__).resolve().parents[3] / ".env")

tokens = count_tokens_approximately


def llm_is_live() -> bool:
    return bool(os.getenv("GROQ_API_KEY"))


def get_llm():
    from langchain_groq import ChatGroq

    return ChatGroq(model=os.getenv("LLM_MODEL", "openai/gpt-oss-120b"), temperature=0)


def get_llm_reply(prompt: str, fake: str) -> str:
    return get_llm().invoke(prompt).content.strip() if llm_is_live() else fake
