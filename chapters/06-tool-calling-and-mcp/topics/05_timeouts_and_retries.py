"""
FUNDAMENTALS - Timeouts and retries

Tools call other systems, and those hang or fail. Without a timeout one slow API blocks the whole agent.

TIMEOUT: a limit for each call. But a timeout does not mean "it did not happen". It means "I do not know". The other
side may still finish the job after you stopped waiting.

RETRY: only when both are true:
  * the error is TEMPORARY (timeout, 429, 503). A wrong argument or "not allowed" fails again every time.
  * running it twice is SAFE: reading, or writing with an idempotency key (chapter 3).
Wait longer after each failure (BACKOFF) and add a little randomness, so that 100 agents do not retry together.

If all attempts fail, tell the model in plain text. It can then choose another way or inform the user.

Read first:
  - AWS Builders' Library, timeouts, retries and backoff: https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/

Run:  python topics/05_timeouts_and_retries.py      (takes about 2 seconds)
"""
import random
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as TooSlow

import _common  # noqa: F401

pool = ThreadPoolExecutor()


class Temporary(Exception):
    """The other system is busy. Worth trying again."""


def call_tool(tool, *args, timeout: float = 0.3, attempts: int = 3, safe_to_repeat: bool = False) -> str:
    if not safe_to_repeat:
        attempts = 1
    for attempt in range(1, attempts + 1):
        try:
            return f"OK {pool.submit(tool, *args).result(timeout=timeout)}"
        except (TooSlow, Temporary) as e:
            problem = "timeout" if isinstance(e, TooSlow) else str(e)
            print(f"   attempt {attempt}: {problem}")
            if attempt < attempts:
                time.sleep(0.05 * 2 ** attempt + random.uniform(0, 0.05))  # backoff + a little randomness
        except ValueError as e:
            return f"ERROR {e}"  # permanent: trying again cannot help
    if safe_to_repeat:
        return "ERROR the service is not available. Tell the user to try later."
    return "UNKNOWN the result is not known. Check the status before doing it again."


calls = {"status": 0}
payments = []


def flaky_status(order_id: str) -> str:
    calls["status"] += 1
    if calls["status"] < 3:
        raise Temporary("503 busy")
    return f"{order_id} is on the truck"


def bad_request(order_id: str) -> str:
    raise ValueError(f"'{order_id}' is not a valid id")


def slow_payment(amount: int) -> str:
    time.sleep(0.6)  # slower than our timeout...
    payments.append(amount)  # ...but the money still moves
    return "paid"


if __name__ == "__main__":
    print("read, busy twice  ->", call_tool(flaky_status, "A-100", safe_to_repeat=True))
    print("wrong argument    ->", call_tool(bad_request, "???", safe_to_repeat=True))
    print("slow payment      ->", call_tool(slow_payment, 90))
    print("payments right after the timeout:", payments)
    time.sleep(0.6)
    print("payments a moment later         :", payments, "<- it happened anyway")

# BREAK IT: call slow_payment with safe_to_repeat=True. Three timeouts, and a moment later you see several payments,
# not one. (The last one may still be running when the line is printed.)
