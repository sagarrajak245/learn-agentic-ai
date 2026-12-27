"""Sets the console to UTF-8 for the topic scripts in this chapter (not a lesson itself). No script here needs an LLM."""
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
