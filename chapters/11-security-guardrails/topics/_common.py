"""
Tiny helper shared by the topic scripts in this chapter (not a lesson itself). No topic needs an API key.

All attacks here are small examples against fake data in this folder. Test only systems that belong to you, or where you
have a written permission.
"""
import sys

# Windows consoles default to cp1252.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
