"""
FUNDAMENTALS - Saga: how to undo half-finished work

An agent books a trip: flight, hotel, payment. The payment fails. There is no ROLLBACK for the systems of three companies.
A SAGA gives every step a COMPENSATION, an action that makes it good again:

  book flight  -> cancel flight
  book hotel   -> cancel hotel
  take money   -> pay it back

If a step fails for good, run the compensations of the finished steps, usually in reverse order.

Remember:
  * a compensation is not an undo. The email was read, the cancellation costs a fee
  * a compensation can fail too. Repeat it (so it must be idempotent), and then call a person
  * put steps that cannot be made good (send an email) at the END. After this point, only go forward
  * after a TIMEOUT you do not know if the step has worked. So compensate it too: "cancel, if it exists"
  * save after every step what is done, or a crash forgets the saga

The LLM may choose the plan. The compensations must be normal code, or a confused model decides how to clean up.

Read first:
  - Microsoft, compensating transaction: https://learn.microsoft.com/en-us/azure/architecture/patterns/compensating-transaction
  - Microsoft, saga: https://learn.microsoft.com/en-us/azure/architecture/patterns/saga

Run:  python topics/08_saga.py
"""
import _common  # noqa: F401


class World:
    def __init__(self, fails: str = "", timeout_at: str = "", cancel_errors: int = 0) -> None:
        self.booked, self.log = set(), []
        self.fails, self.timeout_at, self.cancel_errors = fails, timeout_at, cancel_errors

    def book(self, what: str) -> None:
        if what == self.fails:
            raise RuntimeError(f"{what}: refused")
        self.booked.add(what)
        if what == self.timeout_at:
            raise TimeoutError(f"{what}: no answer")  # but it WAS booked!

    def cancel(self, what: str) -> None:
        if self.cancel_errors > 0:
            self.cancel_errors -= 1
            raise RuntimeError("cancel service down")
        self.booked.discard(what)  # no error if it was never booked: idempotent


def trip(world: World, steps: tuple[str, ...] = ("flight", "hotel", "payment")) -> str:
    started = []
    for step in steps:
        started.append(step)  # noted BEFORE the step, so that a timeout is cleaned up too
        try:
            world.book(step)
        except Exception as e:
            left = [s for s in reversed(started) if not compensate(world, s)]
            return f"{e} -> " + (f"PERSON NEEDED for {left}" if left else "everything cancelled")
    return "booked"


def compensate(world: World, step: str, tries: int = 3) -> bool:
    for _ in range(tries):
        try:
            world.cancel(step)
            return True
        except RuntimeError:
            continue  # a real one waits here (topic 02)
    return False


if __name__ == "__main__":
    for name, world in {
        "all good": World(),
        "payment refused": World(fails="payment"),
        "timeout at the hotel": World(timeout_at="hotel"),
        "cancel fails twice": World(fails="payment", cancel_errors=2),
        "cancel is down": World(fails="payment", cancel_errors=99),
    }.items():
        result = trip(world)
        print(f"{name:21} {result}\n{'':21} still booked: {sorted(world.booked) or 'nothing'}")

# BREAK IT: move `started.append(step)` below the try/except, so that only successful steps are noted. After the timeout
# there is a hotel room that nobody knows about.
