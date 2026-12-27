"""
Tiny helper shared by the topic scripts in this chapter (not a lesson itself). No topic needs an API key.

PRICES: dollars per 1 million tokens (input, cached input, output). Groq, December 2026. Check them again before you use
them: https://console.groq.com/docs/model/openai/gpt-oss-120b
"""
import sys

# Windows consoles default to cp1252.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PRICES = {"big": (0.33, 0.17, 0.71), "small": (0.17, 0.09, 0.36)}  # gpt-oss-120b and gpt-oss-20b


def cost(model: str, tokens_in: int, tokens_out: int, cached: int = 0) -> float:
    price_in, price_cached, price_out = PRICES[model]
    return ((tokens_in - cached) * price_in + cached * price_cached + tokens_out * price_out) / 1_000_000
