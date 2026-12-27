"""
Tiny helper shared by the topic scripts in this chapter (not a lesson itself). No topic needs an API key.
"""
import sys
from pathlib import Path

from dotenv import load_dotenv

# Windows consoles default to cp1252.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# .env lives at the level-1 folder root: topics -> chapter -> chapters -> level-1
load_dotenv(Path(__file__).resolve().parents[3] / ".env")
