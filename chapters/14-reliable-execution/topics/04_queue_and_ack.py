"""
FUNDAMENTALS - Queue, acknowledgement and lease

An agent can work for minutes. A web request should not wait that long. So:
  web server  -> writes a job into a QUEUE and answers at once "accepted, job 7"
  WORKER      -> takes a job, works, and says ACK (acknowledge): "done, delete it"

When should the worker say ACK?
  before the work   a crash loses the job. "At most once"
  after the work    a crash repeats the job. "At least once". This is what you want, plus idempotency

How does the queue know that a worker is dead? It does not. It gives a LEASE: "this job is yours for 30 seconds". No ACK
in this time, and another worker gets it. So a lease must be longer than the work, or the worker must renew it.

"Exactly once" delivery does not exist over a network. At least once + idempotent work has the same effect.

Redis Streams have the same idea: XREADGROUP takes, XACK confirms, XAUTOCLAIM takes over from dead workers.

Read first:
  - Redis Streams, consumer groups: https://redis.io/docs/latest/develop/data-types/streams/

Run:  python topics/04_queue_and_ack.py
"""
import _common  # noqa: F401

LEASE = 30


class Queue:
    def __init__(self, jobs: list[str]) -> None:
        self.free_at = {job: 0 for job in jobs}  # job -> from when on may somebody take it?

    def take(self, now: int) -> str | None:
        for job, free_at in self.free_at.items():
            if free_at <= now:
                self.free_at[job] = now + LEASE
                return job
        return None

    def ack(self, job: str) -> None:
        self.free_at.pop(job, None)


def day(ack_first: bool, work_time: int = 10, crash_at: int = 1) -> list[str]:
    """One worker after the other. The worker with number `crash_at` dies in the middle of its work."""
    queue, done, now = Queue(["job-A", "job-B", "job-C"]), [], 0
    for number in range(20):
        job = queue.take(now)
        if job is None:
            now += 10
            continue
        if ack_first:
            queue.ack(job)
        now += work_time
        if number == crash_at:
            continue  # dead. No result, and no ACK
        done.append(f"{job} at {now}s")
        if not ack_first:
            queue.ack(job)
    return done


if __name__ == "__main__":
    print("ACK before the work:", day(ack_first=True))
    print("ACK after the work :", day(ack_first=False))

    print("\nwork takes 40 seconds, the lease is only 30:")
    queue = Queue(["job-A"])
    print("   second  0, worker 1 takes", queue.take(0))
    print("   second 31, worker 2 takes", queue.take(31), "  <- both are working on it now")

# BREAK IT: set LEASE = 60. The double work is gone. But look at the second list: after the crash, job-B has to wait much
# longer. A short lease repeats work, a long lease reacts slowly to a crash. Renewing a short one solves both.
