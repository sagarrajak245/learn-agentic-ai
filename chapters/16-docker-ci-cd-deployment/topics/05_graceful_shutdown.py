"""
FUNDAMENTALS - Graceful shutdown

Every deployment STOPS your containers. So "the process ends in the middle of a job" is not an accident, it happens every
week. How it goes:
  1. the platform sends the signal SIGTERM: "please stop"
  2. it waits (Docker: 10 seconds, if you do not say anything else)
  3. SIGKILL: the process is gone at once. No `finally`, nothing

What a worker should do after SIGTERM:
  * take no new job
  * finish the current STEP, not the whole job, and save it
  * give the job back, so that another worker can go on at once, without waiting for the lease (chapter 14)

Agents are difficult here, because a job can take 20 minutes. So save after each step, and make the waiting time longer
than one step.

The hidden trap: `CMD python worker.py` starts a shell, and the shell gets the signal, not your program. After 10 seconds
it is killed. Write it as a list: CMD ["python", "worker.py"].

Read first:
  - Docker, stop: https://docs.docker.com/reference/cli/docker/container/stop/
  - The twelve-factor app, disposability: https://12factor.net/disposability

Run:  python topics/05_graceful_shutdown.py
"""
import _common  # noqa: F401

STEPS, STEP_SECONDS, LEASE = 6, 8, 60  # one job: 6 steps with 8 seconds


def deployment(listens: bool, wait: int, stop_at: int = 20) -> str:
    """The old worker started at second 0 and gets SIGTERM at `stop_at`. When is the job done by the new worker?"""
    done = stop_at // STEP_SECONDS  # finished and saved steps
    step_ends = (done + 1) * STEP_SECONDS
    if listens and step_ends <= stop_at + wait:
        done, new_starts, how = done + 1, step_ends, "gave the job back"
    else:
        new_starts, how = LEASE, "was killed, the lease must end first"
    end = new_starts + (STEPS - done) * STEP_SECONDS
    return f"{done} steps saved, the worker {how}. Job done after {end}s"


if __name__ == "__main__":
    print("without deployment     : job done after", STEPS * STEP_SECONDS, "seconds")
    print("listens to SIGTERM     :", deployment(listens=True, wait=10))
    print("does not hear it       :", deployment(listens=False, wait=10))
    print("listens, but only 2 s  :", deployment(listens=True, wait=2))

# BREAK IT: set STEP_SECONDS = 40 (a long LLM call). A worker that listens is killed too, because 10 seconds are not
# enough. Which `wait` do you need?
