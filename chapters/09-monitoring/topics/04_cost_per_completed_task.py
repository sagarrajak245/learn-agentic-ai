"""
FUNDAMENTALS - Cost per completed task

"Cost per call" is easy to measure and leads to bad decisions. A cheap model that fails often is expensive: you pay for
the failed runs too, and then a person has to do the work.

  cost per completed task = cost of ALL runs / number of COMPLETED tasks

And the full version, which is the one to show to your boss:
  (cost of all runs + cost of the people who repair the rest) / all tasks

Record the token numbers and the model name with every run, and calculate the money later. Prices change, tokens do not.

Read first:
  - Groq, model page with prices: https://console.groq.com/docs/model/openai/gpt-oss-120b

Run:  python topics/04_cost_per_completed_task.py
"""
import _common  # noqa: F401

# Dollars per 1 million tokens: (input, output). Groq, December 2026, gpt-oss-120b and gpt-oss-20b. Check them again!
PRICES = {"big": (0.33, 0.71), "small": (0.17, 0.36)}
PERSON = 3.00  # dollars if a colleague has to finish the task. An invented number, use your own.


def run_cost(model: str, tokens_in: int, tokens_out: int) -> float:
    price_in, price_out = PRICES[model]
    return (tokens_in * price_in + tokens_out * price_out) / 1_000_000


# 1000 tasks each: (model, tokens in, tokens out, completed). Invented numbers, not a test of these models.
OPTIONS = {
    "big model": ("big", 14_000, 900, 920),
    "small model": ("small", 14_000, 900, 700),
}

if __name__ == "__main__":
    print("option       | per run  | per completed task | with people, per task")
    for name, (model, tokens_in, tokens_out, completed) in OPTIONS.items():
        n = 1000
        all_runs = n * run_cost(model, tokens_in, tokens_out)
        with_people = (all_runs + (n - completed) * PERSON) / n
        print(f"{name:12} | ${all_runs / n:.5f} | ${all_runs / completed:17.5f} | ${with_people:.3f}")
    # The small model wins the first two columns. In the last one it loses clearly: tokens are cheap, failures are not.

# BREAK IT: set PERSON = 0.001. Now the small model is the best everywhere. So the answer does not depend on the token
# price, but on what a failure costs YOU. Find out that number first.
