"""
Tiny helper shared by the topic scripts in this chapter (not a lesson itself).

No topic needs an API key. The data is made up with a fixed seed, so everybody sees the same numbers.
"""
import sys

# Windows consoles default to cp1252.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def percentile(values: list[float], p: float) -> float:
    """Nearest rank: sort, then take the value that p percent of all values do not exceed."""
    ordered = sorted(values)
    rank = -(-len(ordered) * p // 100)  # round up
    return ordered[max(int(rank), 1) - 1]
