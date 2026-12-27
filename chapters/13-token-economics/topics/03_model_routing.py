"""
FUNDAMENTALS - Model routing

Not every task needs the big model. A ROUTER looks at the task first and chooses:
  easy, frequent, checkable    -> small model
  hard, rare, expensive if wrong -> big model

The router itself must be cheap and fast. A few rules in code are a good start: the type of the task, its length, whether
money is involved. A small classifier is the next step.

Two mistakes of a router do not cost the same:
  * easy task to the big model:  you pay a little too much
  * hard task to the small model: a wrong answer, and a person has to repair it
So if it is not sure, it should choose the big one.

Always compare with the two simple solutions: everything small and everything big. And measure QUALITY per route with
evals (chapter 8), or you only see the money that you saved.

Read first:
  - RouteLLM: https://arxiv.org/abs/2406.18665

Run:  python topics/03_model_routing.py
"""
import random

from _common import cost

# Invented numbers for the lesson, not a test of real models: how often is the answer right?
RIGHT = {("small", "easy"): 0.98, ("small", "hard"): 0.55, ("big", "easy"): 0.99, ("big", "hard"): 0.92}
REPAIR = 0.50  # dollars, if a person must correct a wrong answer
N = 10_000


def day(route, seed: int = 4) -> tuple[float, int]:
    rng = random.Random(seed)
    money, wrong = 0.0, 0
    for _ in range(N):
        kind = "hard" if rng.random() < 0.2 else "easy"
        looks = kind if rng.random() < 0.9 else ("easy" if kind == "hard" else "hard")  # 90% of guesses are right
        model = route(looks)
        money += cost(model, 6000, 300)
        wrong += rng.random() > RIGHT[model, kind]
    return money, wrong


if __name__ == "__main__":
    routes = {
        "everything small": lambda looks: "small",
        "everything big": lambda looks: "big",
        "router": lambda looks: "big" if looks == "hard" else "small",
    }
    print(f"{N:,} tasks         | tokens | wrong | tokens + repair")
    for name, route in routes.items():
        money, wrong = day(route)
        print(f"{name:20} | ${money:5.2f} | {wrong:5} | ${money + wrong * REPAIR:8.2f}")
    # Surprise: the router saves 8 dollars of tokens, and its extra mistakes cost much more. Here "everything big" wins.

# BREAK IT: set REPAIR = 0.03, for example because users simply click "try again". Now the router is the best choice. And
# with REPAIR = 0, "everything small" wins. The right model depends on what a mistake costs, not on the token price.
