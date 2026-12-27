"""
Tiny helper shared by the topic scripts in this chapter (not a lesson itself).

get_llm() -> the Groq chat model, or None if GROQ_API_KEY is not set. Scripts then use a scripted stand-in.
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


def get_llm():
    if not os.getenv("GROQ_API_KEY"):
        return None
    from langchain_groq import ChatGroq

    return ChatGroq(model=os.getenv("LLM_MODEL", "openai/gpt-oss-120b"), temperature=0)
