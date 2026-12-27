"""
Tiny helper shared by the topic scripts in this chapter (not a lesson itself). No topic needs an API key.
"""
import sys

# Windows consoles default to cp1252.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
