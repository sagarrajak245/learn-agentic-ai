"""
CHAPTER 13 PROJECT, part 1 - One door for all LLM calls, with a budget

Every call says who pays (user, task) and why (node). This class
  1. calculates the worst case and RESERVES it, in one step with the check, so that parallel calls cannot cheat
  2. makes the call
  3. saves the real cost in a ledger (SQLite), and gives back the rest

Design choices to notice:
  * The limits are checked BEFORE the call. A refused call costs nothing.
  * A call that never reached the model (rate limit, no connection) costs nothing. After a TIMEOUT we do not
    know if the provider did the work, so the reservation stays. Better to count too much than too little.
  * If the program dies in the middle, the reservation stays too, for the same reason.
  * An unknown model is refused, because its price is unknown.
  * The ledger answers all later questions with SQL: cost by node, by user, by day.
"""
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

# Dollars per 1 million tokens (input, cached input, output). Groq, December 2026. Check them again!
PRICES = {"openai/gpt-oss-120b": (0.33, 0.17, 0.71), "openai/gpt-oss-20b": (0.17, 0.09, 0.36)}
OVERHEAD = 100  # tokens that the provider adds to every call. "hi" was billed as 72 input tokens


class BudgetExceeded(Exception):
    pass


class NotSent(Exception):
    """The call surely did not reach the model, so nobody has to pay."""


@dataclass
class Usage:
    tokens_in: int
    tokens_out: int
    cached: int = 0


def cost(model: str, usage: Usage) -> float:
    price_in, price_cached, price_out = PRICES[model]
    return ((usage.tokens_in - usage.cached) * price_in + usage.cached * price_cached
            + usage.tokens_out * price_out) / 1_000_000


class BudgetedLLM:
    def __init__(self, call: Callable[[str, str, int], tuple[str, Usage]], path: str = ":memory:",
                 per_task: float = 0.01, per_user_day: float = 0.05, per_day: float = 1.00) -> None:
        self.call = call  # (model, prompt, max_out) -> (answer, usage)
        self.limits = {"task": per_task, "user": per_user_day, "day": per_day}
        self.db = sqlite3.connect(path, timeout=10, isolation_level=None)
        self.db.execute("CREATE TABLE IF NOT EXISTS ledger (id INTEGER PRIMARY KEY, day TEXT, user TEXT, task TEXT, "
                        "node TEXT, model TEXT, tokens_in INTEGER, cached INTEGER, tokens_out INTEGER, "
                        "dollars REAL, status TEXT)")

    def ask(self, prompt: str, *, model: str, user: str, task: str, node: str, max_out: int = 500) -> str:
        if model not in PRICES:
            raise ValueError(f"no price for {model}")
        # 3 characters per token is a careful guess for English. The real number comes with the answer.
        worst = Usage(len(prompt) // 3 + OVERHEAD, max_out)
        row = self._reserve(cost(model, worst), model, user, task, node)
        try:
            answer, usage = self.call(model, prompt, max_out)
        except NotSent:
            self._settle(row, Usage(0, 0), 0.0, "not sent")
            raise
        except Exception:
            self.db.execute("UPDATE ledger SET status = 'unknown' WHERE id = ?", (row,))  # the reservation stays
            raise
        self._settle(row, usage, cost(model, usage), "done")
        return answer

    def _reserve(self, dollars: float, model: str, user: str, task: str, node: str) -> int:
        today = date.today().isoformat()
        self.db.execute("BEGIN IMMEDIATE")  # from here, no other process can write: check and reserve are one step
        try:
            for level, where, values in (("task", "task = ?", (task,)),
                                         ("user", "user = ? AND day = ?", (user, today)),
                                         ("day", "day = ?", (today,))):
                query = f"SELECT COALESCE(SUM(dollars), 0) FROM ledger WHERE {where}"
                spent = self.db.execute(query, values).fetchone()[0]
                if spent + dollars > self.limits[level]:
                    raise BudgetExceeded(f"limit per {level}: ${spent:.5f} of ${self.limits[level]:.5f} used")
            row = self.db.execute(
                "INSERT INTO ledger (day, user, task, node, model, dollars, status) "
                "VALUES (?, ?, ?, ?, ?, ?, 'reserved')",
                (today, user, task, node, model, dollars)).lastrowid
            self.db.execute("COMMIT")
            return row
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def _settle(self, row: int, usage: Usage, dollars: float, status: str) -> None:
        self.db.execute("UPDATE ledger SET tokens_in = ?, cached = ?, tokens_out = ?, dollars = ?, status = ? "
                        "WHERE id = ?",
                        (usage.tokens_in, usage.cached, usage.tokens_out, dollars, status, row))

    def report(self, column: str) -> list[tuple]:
        if column not in {"node", "model", "user", "task", "status"}:  # a column name cannot be a ? parameter
            raise ValueError(column)
        return self.db.execute(f"SELECT {column}, COUNT(*), COALESCE(SUM(tokens_in), 0), COALESCE(SUM(tokens_out), 0), "
                               f"SUM(dollars) FROM ledger GROUP BY {column} ORDER BY SUM(dollars) DESC").fetchall()


def groq_call(model: str, prompt: str, max_out: int) -> tuple[str, Usage]:
    """The real thing. The simulation in cost_lab.py uses another function with the same form."""
    import httpx
    from groq import APIConnectionError, APIStatusError, Groq

    try:
        reply = Groq(max_retries=0).chat.completions.create(  # no hidden retries: each one costs money
            model=model, messages=[{"role": "user", "content": prompt}], max_completion_tokens=max_out,
            reasoning_effort="low")
    except APIStatusError as e:
        if e.status_code < 500:  # refused at the door: rate limit, wrong key, wrong request
            raise NotSent(type(e).__name__) from e
        raise
    except APIConnectionError as e:
        if isinstance(e.__cause__, httpx.ConnectError):  # there never was a connection
            raise NotSent(type(e).__name__) from e
        raise  # timeout, or the line broke later: the model may have worked, we do not know
    details = reply.usage.prompt_tokens_details
    cached = (details.cached_tokens or 0) if details else 0
    return reply.choices[0].message.content or "", Usage(reply.usage.prompt_tokens, reply.usage.completion_tokens, cached)
