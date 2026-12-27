"""
FUNDAMENTALS - Circuit breaker

If a service is really down, retries make it worse: every user waits for the timeout, and the service gets no rest. A
circuit breaker remembers the errors and stops calling:

  CLOSED     normal. Count the errors
     | too many errors
     v
  OPEN       do not call at all, fail at once                        <--+
     | after some time                                                  |
     v                                                                  | error
  HALF OPEN  let ONE test call through  --------------------------------+
     | success
     v
  CLOSED

Backoff helps ONE request to be polite. The breaker protects ALL requests together.

Think about what the user gets while it is open: another model, a saved answer, or an honest "please try later".
Count only errors of the service (timeouts, 5xx). A 400 is the mistake of the caller and must not open the breaker.

Read first:
  - Microsoft, circuit breaker: https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker

Run:  python topics/03_circuit_breaker.py
"""
import _common  # noqa: F401


class ServiceDown(Exception):
    pass


class Breaker:
    def __init__(self, max_errors: int = 3, rest: float = 30) -> None:
        self.max_errors, self.rest = max_errors, rest
        self.errors, self.open_until, self.testing = 0, 0.0, False

    def call(self, work, now: float) -> str:
        if self.errors >= self.max_errors:
            if now < self.open_until or self.testing:
                return "OPEN: not called, answer from the small model"
            self.testing = True  # half open: this one may try, all others still wait
        try:
            result = work()
        except ServiceDown:
            self.errors += 1
            self.open_until = now + self.rest
            return f"error {self.errors}, waited 10 seconds for the timeout"
        finally:
            self.testing = False
        self.errors = 0
        return result


if __name__ == "__main__":
    def model_api(now: float) -> str:
        if 10 <= now < 75:  # it is down for about a minute
            raise ServiceDown
        return "ok"

    breaker, called = Breaker(), 0
    for now in range(0, 121, 10):  # one user every 10 seconds
        def work() -> str:
            global called
            called += 1
            return model_api(now)
        print(f"second {now:3}: {breaker.call(work, now)}")
    print(f"\n13 users, {called} real calls")

# BREAK IT: set max_errors=1. One single error now sends everybody away for 30 seconds. And with rest=300, the users wait
# although the service is healthy again. Both numbers need a look at your real error rate (chapter 9).
