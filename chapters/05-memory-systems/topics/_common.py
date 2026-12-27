"""
Tiny helper shared by the topic scripts in this chapter (not a lesson itself).

get_llm_reply(prompt, fake) -> Groq if GROQ_API_KEY is set, otherwise the `fake` text, so scripts run offline.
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


def get_llm_reply(prompt: str, fake: str) -> str:
    if not os.getenv("GROQ_API_KEY"):
        return fake
    from langchain_groq import ChatGroq

    llm = ChatGroq(model=os.getenv("LLM_MODEL", "openai/gpt-oss-120b"), temperature=0)
    return llm.invoke(prompt).content.strip()
